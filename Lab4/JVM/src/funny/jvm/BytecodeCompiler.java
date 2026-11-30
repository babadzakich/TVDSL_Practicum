package funny.jvm;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.math.BigInteger;
import java.util.ArrayDeque;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;
import org.objectweb.asm.ClassWriter;
import org.objectweb.asm.Label;
import org.objectweb.asm.MethodVisitor;
import org.objectweb.asm.Opcodes;
import org.objectweb.asm.Type;

final class BytecodeCompiler implements Opcodes {
    static final String ARRAY_CLASS = "ImmutableIntArray";
    private static final Type ARRAY_TYPE = Type.getObjectType(ARRAY_CLASS);
    private static final Type TUPLE_TYPE = Type.getType(int[].class);

    static Map<String, byte[]> compile(String className, JsonObject module, boolean runtimeAsserts, boolean tuplePojo) {
        if (module.get("schema_version").getAsInt() != 1) {
            throw new IllegalArgumentException("unsupported Funny IR schema version");
        }

        JsonArray functions = module.getAsJsonArray("functions");
        Map<String, String> descriptors = new HashMap<>();
        Map<Integer, TuplePojo> tupleClasses = new LinkedHashMap<>();
        Map<String, TuplePojo> tupleResults = new HashMap<>();
        for (JsonElement entry : functions) {
            JsonObject function = entry.getAsJsonObject();
            String name = string(function, "name");
            JsonArray results = function.getAsJsonArray("returns");
            Type resultType = results.size() == 1 ? valueType(results.get(0).getAsJsonObject()) : TUPLE_TYPE;
            if (tuplePojo && results.size() > 1) {
                TuplePojo tuple = tupleClasses.computeIfAbsent(results.size(),
                        arity -> new TuplePojo(className + "$Tuple" + arity, arity));
                tupleResults.put(name, tuple);
                resultType = tuple.type();
            }
            descriptors.put(name, methodDescriptor(function.getAsJsonArray("params"), resultType));
        }

        RuntimeFormulas formulas = runtimeAsserts ? new RuntimeFormulas(module.getAsJsonArray("formulas")) : null;
        ClassWriter writer = new ClassWriter(ClassWriter.COMPUTE_FRAMES);
        writer.visit(V17, ACC_PUBLIC | ACC_FINAL | ACC_SUPER, className, null, "java/lang/Object", null);
        for (JsonElement entry : functions) {
            JsonObject function = entry.getAsJsonObject();
            String name = string(function, "name");
            MethodVisitor method = writer.visitMethod(ACC_PUBLIC | ACC_STATIC, name, descriptors.get(name), null, null);
            new FunctionEmitter(method, className, descriptors, formulas, tupleResults).emit(function);
        }
        if (formulas != null) {
            formulas.emitUsed(writer, className, descriptors);
        }
        writer.visitEnd();
        Map<String, byte[]> classes = new LinkedHashMap<>();
        for (TuplePojo tuple : tupleClasses.values()) {
            classes.put(tuple.name(), tuple.classBytes());
        }
        classes.put(className, writer.toByteArray());
        return classes;
    }

    private static Type valueType(JsonObject value) {
        return switch (string(value, "type")) {
            case "int" -> Type.INT_TYPE;
            case "int[]" -> ARRAY_TYPE;
            default -> throw unsupported("value type", value);
        };
    }

    private static String methodDescriptor(JsonArray parameters, Type resultType) {
        Type[] argumentTypes = new Type[parameters.size()];
        for (int i = 0; i < parameters.size(); i++) {
            argumentTypes[i] = valueType(parameters.get(i).getAsJsonObject());
        }
        return Type.getMethodDescriptor(resultType, argumentTypes);
    }

    private static String string(JsonObject object, String key) {
        return object.get(key).getAsString();
    }

    private static int integer(JsonObject object, String key) {
        return object.get(key).getAsInt();
    }

    private static IllegalArgumentException unsupported(String field, JsonObject node) {
        return new IllegalArgumentException("unsupported Funny IR " + field + " in " + node);
    }

    private static String position(JsonObject node) {
        JsonObject pos = node.getAsJsonObject("pos");
        return integer(pos, "line") + ":" + integer(pos, "col");
    }

    private record RuntimeFormula(String methodName, String descriptor, JsonObject declaration) {
    }

    private static final class RuntimeFormulas {
        private final Map<String, JsonObject> declarations = new HashMap<>();
        private final Map<String, RuntimeFormula> used = new HashMap<>();
        private final ArrayDeque<RuntimeFormula> pending = new ArrayDeque<>();

        RuntimeFormulas(JsonArray formulas) {
            for (JsonElement entry : formulas) {
                JsonObject formula = entry.getAsJsonObject();
                declarations.put(string(formula, "name"), formula);
            }
        }

        RuntimeFormula reference(JsonObject reference) {
            return used.computeIfAbsent(string(reference, "name"), name -> {
                JsonObject declaration = declarations.get(name);
                JsonArray parameters = declaration.getAsJsonArray("params");
                if (parameters.size() > 255) {
                    throw new IllegalArgumentException(position(reference)
                            + ": runtime formula exceeds the JVM limit of 255 parameters");
                }
                RuntimeFormula formula = new RuntimeFormula("$formula$" + name,
                        methodDescriptor(parameters, Type.BOOLEAN_TYPE), declaration);
                pending.add(formula);
                return formula;
            });
        }

        void emitUsed(ClassWriter writer, String owner, Map<String, String> descriptors) {
            while (!pending.isEmpty()) {
                RuntimeFormula formula = pending.remove();
                MethodVisitor method = writer.visitMethod(ACC_PRIVATE | ACC_STATIC | ACC_SYNTHETIC,
                        formula.methodName(), formula.descriptor(), null, null);
                new FunctionEmitter(method, owner, descriptors, this, Map.of()).emitFormula(formula.declaration());
            }
        }
    }

    private record Slot(int index, Type type) {
    }

    private static final class FunctionEmitter {
        private final MethodVisitor method;
        private final String owner;
        private final Map<String, String> descriptors;
        private final RuntimeFormulas formulas;
        private final Map<String, TuplePojo> tupleResults;
        private final Map<Integer, Type> valueTypes = new HashMap<>();
        private final Map<String, Integer> namedValues = new HashMap<>();
        private final Map<Integer, Slot> slots = new HashMap<>();
        private final Map<Integer, Label> labels = new HashMap<>();

        FunctionEmitter(MethodVisitor method, String owner, Map<String, String> descriptors, RuntimeFormulas formulas,
                Map<String, TuplePojo> tupleResults) {
            this.method = method;
            this.owner = owner;
            this.descriptors = descriptors;
            this.formulas = formulas;
            this.tupleResults = tupleResults;
        }

        void emit(JsonObject function) {
            TuplePojo resultTuple = tupleResults.get(string(function, "name"));
            for (JsonElement entry : function.getAsJsonArray("params")) {
                JsonObject parameter = entry.getAsJsonObject();
                addParameter(parameter, integer(parameter, "value"));
            }
            for (JsonElement entry : function.getAsJsonArray("values")) {
                JsonObject value = entry.getAsJsonObject();
                int id = integer(value, "id");
                valueTypes.put(id, valueType(value));
                if (formulas != null && !string(value, "kind").equals("temporary")) {
                    namedValues.put(string(value, "name"), id);
                }
            }
            JsonArray blocks = function.getAsJsonArray("blocks");
            for (JsonElement block : blocks) {
                labels.put(integer(block.getAsJsonObject(), "id"), new Label());
            }

            method.visitCode();
            jump(labels.get(integer(function, "entry")));
            for (JsonElement entry : blocks) {
                JsonObject block = entry.getAsJsonObject();
                method.visitLabel(labels.get(integer(block, "id")));
                for (JsonElement instruction : block.getAsJsonArray("instructions")) {
                    emitInstruction(instruction.getAsJsonObject());
                }
                emitTerminator(block.getAsJsonObject("terminator"), resultTuple);
            }
            method.visitMaxs(0, 0);
            method.visitEnd();
        }

        void emitFormula(JsonObject formula) {
            JsonArray parameters = formula.getAsJsonArray("params");
            for (int i = 0; i < parameters.size(); i++) {
                addParameter(parameters.get(i).getAsJsonObject(), i);
            }
            method.visitCode();
            Label yes = new Label();
            Label no = new Label();
            emitBranch(formula.getAsJsonObject("body"), yes, no);
            method.visitLabel(yes);
            method.visitInsn(ICONST_1);
            method.visitInsn(IRETURN);
            method.visitLabel(no);
            method.visitInsn(ICONST_0);
            method.visitInsn(IRETURN);
            method.visitMaxs(0, 0);
            method.visitEnd();
        }

        private void addParameter(JsonObject parameter, int id) {
            slots.put(id, new Slot(slots.size(), valueType(parameter)));
            if (formulas != null) {
                namedValues.put(string(parameter, "name"), id);
            }
        }

        private void emitInstruction(JsonObject instruction) {
            String opcode = string(instruction, "op");
            if (opcode.equals("assert") || opcode.equals("assume")) {
                if (formulas != null) {
                    emitCheck(opcode, instruction);
                }
                return;
            }
            JsonArray operands = instruction.getAsJsonArray("operands");
            for (JsonElement entry : operands) {
                JsonObject operand = entry.getAsJsonObject();
                if (operand.has("value")) {
                    load(integer(operand, "value"));
                } else {
                    pushInt(integer(operand, "int"));
                }
            }

            JsonArray defs = instruction.getAsJsonArray("defs");
            switch (opcode) {
                case "const", "copy" -> { }
                case "neg" -> method.visitInsn(INEG);
                case "add", "sub", "mul", "div" -> emitArithmetic(opcode);
                case "load_element" -> callArray("get", "(I)I");
                case "array_set" -> callArray("with", "(II)" + ARRAY_TYPE.getDescriptor());
                case "call" -> {
                    emitCall(string(instruction, "callee"), defs);
                    return;
                }
                default -> throw unsupported("instruction", instruction);
            }
            store(defs.get(0).getAsInt());
        }

        private void emitCall(String callee, JsonArray defs) {
            invokeFunction(callee);
            if (defs.size() == 1) {
                store(defs.get(0).getAsInt());
                return;
            }
            TuplePojo tuple = tupleResults.get(callee);
            for (int i = 0; i < defs.size(); i++) {
                method.visitInsn(DUP);
                if (tuple == null) {
                    pushInt(i);
                    method.visitInsn(IALOAD);
                } else {
                    method.visitFieldInsn(GETFIELD, tuple.name(), TuplePojo.fieldName(i), "I");
                }
                store(defs.get(i).getAsInt());
            }
            method.visitInsn(POP);
        }

        private void invokeFunction(String callee) {
            if (callee.equals("length")) {
                callArray("length", "()I");
            } else {
                method.visitMethodInsn(INVOKESTATIC, owner, callee, descriptors.get(callee), false);
            }
        }

        private void emitCheck(String opcode, JsonObject instruction) {
            Label pass = new Label();
            Label fail = new Label();
            emitBranch(instruction.getAsJsonObject("predicate"), pass, fail);
            method.visitLabel(fail);
            method.visitTypeInsn(NEW, "java/lang/AssertionError");
            method.visitInsn(DUP);
            method.visitLdcInsn(opcode + " failed at " + position(instruction));
            method.visitMethodInsn(INVOKESPECIAL, "java/lang/AssertionError", "<init>", "(Ljava/lang/Object;)V", false);
            method.visitInsn(ATHROW);
            method.visitLabel(pass);
        }

        private void emitTerminator(JsonObject terminator, TuplePojo resultTuple) {
            switch (string(terminator, "kind")) {
                case "jump" -> jump(labels.get(integer(terminator, "target")));
                case "branch" -> emitBranch(terminator.getAsJsonObject("condition"),
                        labels.get(integer(terminator, "true")), labels.get(integer(terminator, "false")));
                case "return" -> emitReturn(terminator.getAsJsonArray("values"), resultTuple);
                default -> throw unsupported("terminator", terminator);
            }
        }

        private void emitBranch(JsonObject condition, Label ifTrue, Label ifFalse) {
            String kind = string(condition, "kind");
            switch (kind) {
                case "bool" -> jump(condition.get("value").getAsBoolean() ? ifTrue : ifFalse);
                case "compare" -> {
                    emitExpression(condition.getAsJsonObject("lhs"));
                    emitExpression(condition.getAsJsonObject("rhs"));
                    int opcode = switch (string(condition, "op")) {
                        case "==" -> IF_ICMPEQ;
                        case "!=" -> IF_ICMPNE;
                        case "<" -> IF_ICMPLT;
                        case "<=" -> IF_ICMPLE;
                        case ">" -> IF_ICMPGT;
                        case ">=" -> IF_ICMPGE;
                        default -> throw unsupported("comparison", condition);
                    };
                    method.visitJumpInsn(opcode, ifTrue);
                    jump(ifFalse);
                }
                case "not" -> emitBranch(condition.getAsJsonObject("operand"), ifFalse, ifTrue);
                case "and", "or", "implies" -> {
                    Label right = new Label();
                    Label leftTrue = kind.equals("or") ? ifTrue : right;
                    Label leftFalse = kind.equals("and") ? ifFalse : kind.equals("or") ? right : ifTrue;
                    // CFG conditions use precomputed operands. Runtime predicates evaluate the right side on demand.
                    emitBranch(condition.getAsJsonObject("lhs"), leftTrue, leftFalse);
                    method.visitLabel(right);
                    emitBranch(condition.getAsJsonObject("rhs"), ifTrue, ifFalse);
                }
                case "formula_ref" -> {
                    RuntimeFormula formula = formulas.reference(condition);
                    emitArguments(condition.getAsJsonArray("args"));
                    method.visitMethodInsn(INVOKESTATIC, owner, formula.methodName(), formula.descriptor(), false);
                    method.visitJumpInsn(IFNE, ifTrue);
                    jump(ifFalse);
                }
                case "quantifier" -> throw new IllegalArgumentException(position(condition)
                        + ": quantified predicates are unsupported with --runtime-asserts");
                default -> throw unsupported("branch condition", condition);
            }
        }

        private void emitExpression(JsonObject expression) {
            switch (string(expression, "kind")) {
                case "value" -> load(integer(expression, "id"));
                case "var" -> load(namedValues.get(string(expression, "name")));
                case "int" -> pushInt(new BigInteger(string(expression, "value")).intValue());
                case "array_access" -> {
                    load(namedValues.get(string(expression, "array")));
                    emitExpression(expression.getAsJsonObject("index"));
                    callArray("get", "(I)I");
                }
                case "call" -> {
                    emitArguments(expression.getAsJsonArray("args"));
                    invokeFunction(string(expression, "callee"));
                }
                case "neg" -> {
                    emitExpression(expression.getAsJsonObject("operand"));
                    method.visitInsn(INEG);
                }
                case "binary" -> {
                    emitExpression(expression.getAsJsonObject("lhs"));
                    emitExpression(expression.getAsJsonObject("rhs"));
                    emitArithmetic(string(expression, "op"));
                }
                default -> throw unsupported("predicate expression", expression);
            }
        }

        private void emitArguments(JsonArray arguments) {
            for (JsonElement argument : arguments) {
                emitExpression(argument.getAsJsonObject());
            }
        }

        private void emitArithmetic(String operation) {
            method.visitInsn(switch (operation) {
                case "add", "+" -> IADD;
                case "sub", "-" -> ISUB;
                case "mul", "*" -> IMUL;
                case "div", "/" -> IDIV;
                default -> throw new IllegalArgumentException("unsupported Funny arithmetic operator " + operation);
            });
        }

        private void emitReturn(JsonArray values, TuplePojo tuple) {
            if (values.size() == 1) {
                int id = values.get(0).getAsInt();
                load(id);
                method.visitInsn(slot(id).type().getOpcode(IRETURN));
                return;
            }
            if (tuple != null) {
                method.visitTypeInsn(NEW, tuple.name());
                method.visitInsn(DUP);
                for (JsonElement value : values) {
                    load(value.getAsInt());
                }
                method.visitMethodInsn(INVOKESPECIAL, tuple.name(), "<init>", tuple.constructorDescriptor(), false);
                method.visitInsn(ARETURN);
                return;
            }
            pushInt(values.size());
            method.visitIntInsn(NEWARRAY, T_INT);
            for (int i = 0; i < values.size(); i++) {
                method.visitInsn(DUP);
                pushInt(i);
                load(values.get(i).getAsInt());
                method.visitInsn(IASTORE);
            }
            method.visitInsn(ARETURN);
        }

        private void callArray(String name, String descriptor) {
            method.visitMethodInsn(INVOKEVIRTUAL, ARRAY_CLASS, name, descriptor, false);
        }

        private void jump(Label target) {
            method.visitJumpInsn(GOTO, target);
        }

        private void load(int id) {
            Slot slot = slot(id);
            method.visitVarInsn(slot.type().getOpcode(ILOAD), slot.index());
        }

        private void store(int id) {
            Slot slot = slot(id);
            method.visitVarInsn(slot.type().getOpcode(ISTORE), slot.index());
        }

        private Slot slot(int id) {
            // Keep the ABI parameter slots and allocate other slots only when emitted code uses them.
            return slots.computeIfAbsent(id, value -> {
                int index = slots.size();
                if (index >= 65_535) {
                    throw new IllegalArgumentException("JVM method exceeds the limit of 65535 local slots");
                }
                return new Slot(index, valueTypes.get(value));
            });
        }

        private void pushInt(int value) {
            if (value >= -1 && value <= 5) {
                method.visitInsn(ICONST_0 + value);
            } else if (value >= Byte.MIN_VALUE && value <= Byte.MAX_VALUE) {
                method.visitIntInsn(BIPUSH, value);
            } else if (value >= Short.MIN_VALUE && value <= Short.MAX_VALUE) {
                method.visitIntInsn(SIPUSH, value);
            } else {
                method.visitLdcInsn(value);
            }
        }
    }
}
