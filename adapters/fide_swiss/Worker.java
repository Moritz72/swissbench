// The adapter side of the protocol of WorkerEngineWrapper. It belongs to the package of
// the command line interface to call it without leaving the process.
package io.github.markdechamps.fideswiss.cli;

import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.util.regex.Pattern;

public final class Worker {

    private static final Pattern ESCAPE = Pattern.compile("\\\\(u[0-9a-fA-F]{4}|.)");

    public static void main(String[] arguments) throws IOException {
        var requests = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));

        for (var line = requests.readLine(); line != null; line = requests.readLine()) {
            System.out.println(getReply(line));
            System.out.flush();
        }
    }

    private static String getReply(String request) {
        try {
            var out = new ByteArrayOutputStream();
            var err = new ByteArrayOutputStream();
            var cli = new Main(InputStream.nullInputStream(), new PrintStream(out), new PrintStream(err));
            // Without a file after "-p" the pairs are printed.
            var status = cli.run("--" + getString(request, "method"), getString(request, "trf_file"), "-p");

            return switch (status) {
                case Main.SUCCESS -> "{\"result\": [" + toPairs(out.toString()) + "]}";
                case Main.NO_LEGAL_PAIRING -> "{\"result\": []}";
                default -> toError(err.toString());
            };
        } catch (Throwable error) {
            return toError(error.toString());
        }
    }

    // The JDK has no JSON parser and only two strings are needed.
    private static String getString(String json, String key) {
        var matcher = Pattern.compile("\"" + key + "\": \"((?:[^\"\\\\]|\\\\.)*)\"").matcher(json);
        if (!matcher.find()) {
            throw new IllegalArgumentException("Missing key " + key);
        }
        return ESCAPE.matcher(matcher.group(1)).replaceAll(escape -> {
            var code = escape.group(1);
            var character = code.length() == 1 ? code : Character.toString(Integer.parseInt(code.substring(1), 16));
            return java.util.regex.Matcher.quoteReplacement(character);
        });
    }

    // The first line holds the number of pairs, every other one is "white black".
    private static String toPairs(String reply) {
        var pairs = reply.lines().skip(1).map(line -> "[" + line.replace(" ", ", ") + "]");
        return String.join(", ", pairs.toList());
    }

    private static String toError(String message) {
        var escaped = message.replace("\\", "\\\\").replace("\"", "\\\"").replaceAll("\\p{Cntrl}", " ");
        return "{\"error\": \"" + escaped + "\"}";
    }
}
