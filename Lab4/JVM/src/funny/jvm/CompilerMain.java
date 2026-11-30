package funny.jvm;

import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.InputStream;
import java.io.Serial;
import java.nio.charset.StandardCharsets;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.NoSuchFileException;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.nio.file.attribute.BasicFileAttributes;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import javax.lang.model.SourceVersion;
import org.objectweb.asm.ClassTooLargeException;
import org.objectweb.asm.MethodTooLargeException;

public final class CompilerMain {
    private static final String USAGE = """
            Usage:
              funnyjvm compile FILE [--class NAME] [--out DIR] [--no-opt] [--runtime-asserts] [--tuple-pojo]
              funnyjvm run FILE --function NAME [--class NAME] [--no-opt] [--runtime-asserts]
                           [--tuple-pojo] [--runtime-classpath PATH] [-- ARG ...]

            Use decimal integers and arrays like [1,2] as arguments.
            FUNNY_JVM_RUNTIME_CLASSPATH can supply the course's ImmutableIntArray for run.
            """;

    private CompilerMain() {
    }

    public static void main(String[] args) throws Throwable {
        int status;
        try {
            status = execute(args);
        } catch (CommandError | IOException error) {
            System.err.println("funnyjvm: " + error.getMessage());
            status = 2;
        }
        if (status != 0) {
            System.exit(status);
        }
    }

    private static int execute(String[] args) throws Throwable {
        if (args.length == 1 && (args[0].equals("--help") || args[0].equals("-h"))) {
            System.out.print(USAGE);
            return 0;
        }
        Options options = parseOptions(args);
        List<String> command = new ArrayList<>();
        command.add(System.getProperty("funny.frontend"));
        command.add("--jvm-ir");
        if (options.noOpt()) {
            command.add("--no-opt");
        }
        command.add(options.source().toAbsolutePath().toString());
        Process frontend = new ProcessBuilder(command).redirectError(ProcessBuilder.Redirect.INHERIT).start();
        frontend.getOutputStream().close();
        String ir;
        try (InputStream output = frontend.getInputStream()) {
            ir = new String(output.readAllBytes(), StandardCharsets.UTF_8);
        }
        int status = frontend.waitFor();
        if (status != 0) {
            return status;
        }

        Map<String, byte[]> classes;
        try {
            classes = BytecodeCompiler.compile(options.className(), JsonParser.parseString(ir).getAsJsonObject(),
                    options.runtimeAsserts(), options.tuplePojo());
        } catch (IllegalArgumentException | MethodTooLargeException | ClassTooLargeException error) {
            throw new CommandError(error.getMessage());
        }
        if (options.function() == null) {
            writeClasses(options.output(), options.className(), classes);
            System.out.println(classPath(options.output(), options.className()));
        } else {
            Path temporary = Files.createTempDirectory("funnyjvm-");
            try {
                writeClasses(temporary, options.className(), classes);
                System.out.println(RuntimeRunner.invoke(temporary, options.className(), options.function(),
                        options.arguments(), options.runtimeClasspath()));
            } finally {
                for (String name : classes.keySet()) {
                    Files.deleteIfExists(classPath(temporary, name));
                }
                Files.deleteIfExists(temporary);
            }
        }
        return 0;
    }

    private static Path classPath(Path directory, String name) {
        return directory.resolve(name + ".class");
    }

    private static void writeClasses(Path directory, String module, Map<String, byte[]> classes) throws IOException {
        Files.createDirectories(directory);
        Map<Path, Path> staged = new LinkedHashMap<>();
        try {
            for (var entry : classes.entrySet()) {
                String name = entry.getKey();
                Path destination = classPath(directory, name);
                BasicFileAttributes existing = existingClass(destination);
                if (existing != null && existing.isDirectory()) {
                    throw new IOException("class output is a directory: " + destination);
                }
                Path temp = Files.createTempFile(directory, ".funnyjvm-", ".tmp");
                staged.put(destination, temp);
                Files.write(temp, entry.getValue());
                if (!name.equals(module) && existing != null
                        && (!existing.isRegularFile() || Files.mismatch(temp, destination) != -1)) {
                    throw new IOException("tuple class output conflicts with an existing file: " + destination);
                }
            }
            // The compiler orders stable tuple classes before the module that depends on them.
            for (var entry : staged.entrySet()) {
                publishClass(entry.getValue(), entry.getKey());
            }
        } finally {
            for (Path temp : staged.values()) {
                Files.deleteIfExists(temp);
            }
        }
    }

    private static BasicFileAttributes existingClass(Path destination) throws IOException {
        try {
            return Files.readAttributes(destination, BasicFileAttributes.class, LinkOption.NOFOLLOW_LINKS);
        } catch (NoSuchFileException error) {
            return null;
        }
    }

    private static void publishClass(Path staged, Path destination) throws IOException {
        try {
            Files.move(staged, destination, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
        } catch (AtomicMoveNotSupportedException error) {
            Files.move(staged, destination, StandardCopyOption.REPLACE_EXISTING);
        }
    }

    private static Options parseOptions(String[] args) throws CommandError {
        if (args.length < 2 || (!args[0].equals("compile") && !args[0].equals("run"))) {
            throw new CommandError("expected compile or run followed by a source file (see --help)");
        }
        boolean run = args[0].equals("run");
        Path source = Path.of(args[1]);
        Path filename = source.getFileName();
        String name = filename == null ? "" : filename.toString().replaceFirst("\\.funny$", "");
        Path output = Path.of(".");
        String function = null;
        String runtimeClasspath = System.getenv().getOrDefault("FUNNY_JVM_RUNTIME_CLASSPATH", "");
        boolean noOpt = false;
        boolean runtimeAsserts = false;
        boolean tuplePojo = false;
        List<String> arguments = List.of();
        for (int i = 2; i < args.length; i++) {
            String option = args[i];
            if (option.equals("--") && run) {
                arguments = Arrays.asList(args).subList(i + 1, args.length);
                break;
            }
            switch (option) {
                case "--class" -> name = optionValue(args, ++i, option);
                case "--out" -> {
                    if (run) throw new CommandError("--out is only available for compile");
                    output = Path.of(optionValue(args, ++i, option));
                }
                case "--function" -> {
                    if (!run) throw new CommandError("--function is only available for run");
                    function = optionValue(args, ++i, option);
                }
                case "--runtime-classpath" -> {
                    if (!run) throw new CommandError("--runtime-classpath is only available for run");
                    runtimeClasspath = optionValue(args, ++i, option);
                }
                case "--no-opt" -> noOpt = true;
                case "--runtime-asserts" -> runtimeAsserts = true;
                case "--tuple-pojo" -> tuplePojo = true;
                default -> throw new CommandError("unknown option " + option + " (see --help)");
            }
        }
        if (run && function == null) {
            throw new CommandError("run requires --function NAME");
        }
        if (!SourceVersion.isIdentifier(name) || name.equals(BytecodeCompiler.ARRAY_CLASS)) {
            throw new CommandError("invalid JVM class name '" + name + "' (use --class NAME)");
        }
        if (TuplePojo.isReservedName(name)) {
            throw new CommandError("reserved tuple class name '" + name + "' (use --class NAME)");
        }
        return new Options(source, name, output, function, runtimeClasspath, noOpt, runtimeAsserts, tuplePojo,
                arguments);
    }

    private static String optionValue(String[] args, int index, String option) throws CommandError {
        if (index >= args.length || args[index].startsWith("--")) {
            throw new CommandError(option + " requires a value");
        }
        return args[index];
    }

    private record Options(Path source, String className, Path output, String function,
            String runtimeClasspath, boolean noOpt, boolean runtimeAsserts, boolean tuplePojo, List<String> arguments) {
    }

    static final class CommandError extends Exception {
        @Serial
        private static final long serialVersionUID = 1L;

        CommandError(String message) {
            super(message);
        }
    }
}
