package funny.jvm;

import com.google.gson.Gson;
import funny.jvm.CompilerMain.CommandError;
import java.io.File;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.lang.reflect.Modifier;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.regex.Pattern;

final class RuntimeRunner {
    private static final Gson JSON = new Gson();

    private RuntimeRunner() {
    }

    static String invoke(Path output, String className, String functionName, List<String> arguments,
            String runtimeClasspath) throws Throwable {
        List<URL> urls = new ArrayList<>();
        urls.add(output.toUri().toURL());
        for (String entry : runtimeClasspath.split(Pattern.quote(File.pathSeparator))) {
            if (!entry.isEmpty()) {
                urls.add(Path.of(entry).toUri().toURL());
            }
        }
        try (URLClassLoader loader = new URLClassLoader(urls.toArray(URL[]::new))) {
            Class<?> module = Class.forName(className, true, loader);
            Method function;
            try {
                function = findFunction(module, functionName);
            } catch (NoClassDefFoundError error) {
                if (BytecodeCompiler.ARRAY_CLASS.equals(error.getMessage())) {
                    throw new CommandError("ImmutableIntArray is required (use --runtime-classpath PATH)");
                }
                throw error;
            }
            Class<?>[] types = function.getParameterTypes();
            if (types.length != arguments.size()) {
                throw new CommandError(functionName + " expects " + types.length + " arguments, got " + arguments.size());
            }
            Object[] values = new Object[types.length];
            for (int i = 0; i < values.length; i++) {
                String argument = arguments.get(i);
                values[i] = types[i] == int.class ? parseInt(argument)
                        : types[i].getMethod("copyOf", int[].class).invoke(null, (Object) parseArray(argument));
            }
            Object result;
            try {
                result = function.invoke(null, values);
            } catch (InvocationTargetException error) {
                throw error.getCause();
            }
            if (result instanceof Integer || result instanceof int[]) {
                return JSON.toJson(result);
            }
            Class<?> returnType = function.getReturnType();
            return JSON.toJson(returnType.getName().equals(BytecodeCompiler.ARRAY_CLASS)
                    ? readArray(result) : readTuple(result, returnType));
        }
    }

    private static Method findFunction(Class<?> module, String name) throws CommandError {
        for (Method method : module.getDeclaredMethods()) {
            int modifiers = method.getModifiers();
            if (method.getName().equals(name) && Modifier.isPublic(modifiers) && Modifier.isStatic(modifiers)) {
                return method;
            }
        }
        throw new CommandError("unknown Funny function '" + name + "'");
    }

    private static int parseInt(String value) throws CommandError {
        try {
            return Integer.parseInt(value.trim());
        } catch (NumberFormatException error) {
            throw new CommandError("expected a 32-bit integer, got '" + value + "'");
        }
    }

    private static int[] parseArray(String value) throws CommandError {
        String input = value.trim();
        if (!input.startsWith("[") || !input.endsWith("]")) {
            throw new CommandError("expected an integer array like [1,2], got '" + value + "'");
        }
        String items = input.substring(1, input.length() - 1).trim();
        if (items.isEmpty()) {
            return new int[0];
        }
        String[] elements = items.split(",", -1);
        int[] result = new int[elements.length];
        for (int i = 0; i < elements.length; i++) {
            result[i] = parseInt(elements[i]);
        }
        return result;
    }

    private static int[] readArray(Object array) throws ReflectiveOperationException {
        Class<?> type = array.getClass();
        int[] result = new int[(int) type.getMethod("length").invoke(array)];
        Method get = type.getMethod("get", int.class);
        for (int i = 0; i < result.length; i++) {
            result[i] = (int) get.invoke(array, i);
        }
        return result;
    }

    private static int[] readTuple(Object tuple, Class<?> type) throws ReflectiveOperationException {
        int[] values = new int[type.getFields().length];
        for (int i = 0; i < values.length; i++) {
            values[i] = type.getField(TuplePojo.fieldName(i)).getInt(tuple);
        }
        return values;
    }
}
