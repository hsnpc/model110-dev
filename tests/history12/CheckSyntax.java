import com.sun.source.util.JavacTask;
import java.util.List;
import javax.tools.Diagnostic;
import javax.tools.DiagnosticCollector;
import javax.tools.JavaFileObject;
import javax.tools.ToolProvider;

// Parse without resolving Android classes. An Android build still needs its SDK.
class CheckSyntax {
    public static void main(String[] args) throws Exception {
        if (args.length == 0) throw new IllegalArgumentException("No Java sources");
        var compiler = ToolProvider.getSystemJavaCompiler();
        var messages = new DiagnosticCollector<JavaFileObject>();
        try (var files = compiler.getStandardFileManager(messages, null, null)) {
            var task = (JavacTask) compiler.getTask(null, files, messages,
                    List.of("-source", "17", "-proc:none"), null, files.getJavaFileObjects(args));
            task.parse();
            for (var message : messages.getDiagnostics()) {
                if (message.getKind() == Diagnostic.Kind.ERROR) {
                    throw new IllegalStateException(message.toString());
                }
            }
        }
        System.out.println("Parsed " + args.length + " source file(s) as Java 17, syntax only");
    }
}
