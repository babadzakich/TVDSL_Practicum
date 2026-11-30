package funny.jvm;

import java.util.regex.Pattern;
import org.objectweb.asm.ClassWriter;
import org.objectweb.asm.MethodVisitor;
import org.objectweb.asm.Opcodes;
import org.objectweb.asm.Type;

record TuplePojo(String name, int arity) implements Opcodes {
    private static final int MAX_ARITY = 254;
    private static final Pattern GENERATED_SUFFIX = Pattern.compile("\\$Tuple([1-9][0-9]{0,2})$");

    TuplePojo {
        // An instance constructor uses one descriptor slot for its receiver.
        if (arity > MAX_ARITY) {
            throw new IllegalArgumentException("tuple POJO supports at most " + MAX_ARITY + " return values: " + name);
        }
    }

    static boolean isReservedName(String name) {
        var suffix = GENERATED_SUFFIX.matcher(name);
        if (!suffix.find()) {
            return false;
        }
        int size = Integer.parseInt(suffix.group(1));
        return size >= 2 && size <= MAX_ARITY;
    }

    Type type() {
        return Type.getObjectType(name);
    }

    String constructorDescriptor() {
        return "(" + "I".repeat(arity) + ")V";
    }

    static String fieldName(int index) {
        return "value" + index;
    }

    byte[] classBytes() {
        ClassWriter writer = new ClassWriter(ClassWriter.COMPUTE_FRAMES);
        writer.visit(V17, ACC_PUBLIC | ACC_FINAL | ACC_SUPER, name, null, "java/lang/Object", null);
        for (int i = 0; i < arity; i++) {
            writer.visitField(ACC_PUBLIC | ACC_FINAL, fieldName(i), "I", null, null).visitEnd();
        }

        MethodVisitor constructor = writer.visitMethod(ACC_PUBLIC, "<init>", constructorDescriptor(), null, null);
        constructor.visitCode();
        constructor.visitVarInsn(ALOAD, 0);
        constructor.visitMethodInsn(INVOKESPECIAL, "java/lang/Object", "<init>", "()V", false);
        for (int i = 0; i < arity; i++) {
            constructor.visitVarInsn(ALOAD, 0);
            constructor.visitVarInsn(ILOAD, i + 1);
            constructor.visitFieldInsn(PUTFIELD, name, fieldName(i), "I");
        }
        constructor.visitInsn(RETURN);
        constructor.visitMaxs(0, 0);
        constructor.visitEnd();
        writer.visitEnd();
        return writer.toByteArray();
    }
}
