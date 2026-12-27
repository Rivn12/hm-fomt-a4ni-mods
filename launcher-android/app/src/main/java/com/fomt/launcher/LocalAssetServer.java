package com.fomt.launcher;

import android.content.res.AssetManager;

import java.io.BufferedOutputStream;
import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Lightweight local HTTP server serving APK assets/web/ on a FIXED port on 127.0.0.1.
 *
 * Using a fixed port is CRITICAL so Chromium/WebView preserves the exact same origin
 * across app restarts — otherwise OPFS, IndexedDB, and localStorage (game saves &
 * save states!) get wiped/isolated on every launch.
 */
public class LocalAssetServer {
    private static final String ASSET_ROOT = "web";
    private static final int[] CANDIDATE_PORTS = { 48271, 48272, 48273, 48274, 0 };

    private final AssetManager assets;
    private ServerSocket serverSocket;
    private ExecutorService pool;
    private volatile boolean running = false;
    private int port = -1;

    public LocalAssetServer(AssetManager assets) {
        this.assets = assets;
    }

    public int start() throws IOException {
        if (running) return port;
        IOException lastErr = null;
        InetAddress loopback = InetAddress.getByName("127.0.0.1");
        for (int candidate : CANDIDATE_PORTS) {
            try {
                ServerSocket ss = new ServerSocket(candidate, 32, loopback);
                ss.setReuseAddress(true);
                serverSocket = ss;
                break;
            } catch (IOException e) {
                lastErr = e;
            }
        }
        if (serverSocket == null) {
            throw (lastErr != null) ? lastErr : new IOException("No available local port");
        }
        port = serverSocket.getLocalPort();
        running = true;
        pool = Executors.newCachedThreadPool();

        pool.execute(() -> {
            while (running) {
                try {
                    Socket client = serverSocket.accept();
                    pool.execute(() -> handleClient(client));
                } catch (IOException e) {
                    if (running) {
                        e.printStackTrace();
                    }
                }
            }
        });
        return port;
    }

    public void stop() {
        running = false;
        try {
            if (serverSocket != null) serverSocket.close();
        } catch (IOException ignored) {}
        if (pool != null) pool.shutdownNow();
    }

    public int getPort() {
        return port;
    }

    private void handleClient(Socket socket) {
        try (Socket s = socket;
             BufferedReader reader = new BufferedReader(new InputStreamReader(s.getInputStream(), StandardCharsets.US_ASCII));
             OutputStream out = new BufferedOutputStream(s.getOutputStream())) {

            String requestLine = reader.readLine();
            if (requestLine == null || requestLine.isEmpty()) return;

            String line;
            while ((line = reader.readLine()) != null && !line.isEmpty()) {
                // drain headers
            }

            String[] parts = requestLine.split(" ");
            if (parts.length < 2) {
                sendError(out, 400, "Bad Request");
                return;
            }
            String method = parts[0];
            String rawPath = parts[1];
            int qIdx = rawPath.indexOf('?');
            if (qIdx >= 0) rawPath = rawPath.substring(0, qIdx);
            rawPath = URLDecoder.decode(rawPath, "UTF-8");

            if (rawPath.equals("/") || rawPath.isEmpty()) {
                rawPath = "/index.html";
            }
            if (rawPath.contains("..")) {
                sendError(out, 403, "Forbidden");
                return;
            }

            String assetPath = ASSET_ROOT + rawPath;
            try (InputStream is = assets.open(assetPath)) {
                byte[] buf = new byte[16384];
                java.io.ByteArrayOutputStream baos = new java.io.ByteArrayOutputStream();
                int r;
                while ((r = is.read(buf)) != -1) {
                    baos.write(buf, 0, r);
                }
                byte[] body = baos.toByteArray();
                String mime = guessMime(assetPath);

                String headers = "HTTP/1.1 200 OK\r\n" +
                        "Content-Type: " + mime + "\r\n" +
                        "Content-Length: " + body.length + "\r\n" +
                        "Cache-Control: no-cache\r\n" +
                        "Connection: close\r\n\r\n";
                out.write(headers.getBytes(StandardCharsets.US_ASCII));
                if (!"HEAD".equalsIgnoreCase(method)) {
                    out.write(body);
                }
                out.flush();
            } catch (IOException notFound) {
                sendError(out, 404, "Not Found: " + rawPath);
            }
        } catch (IOException ignored) {
        }
    }

    private void sendError(OutputStream out, int code, String msg) throws IOException {
        byte[] body = msg.getBytes(StandardCharsets.UTF_8);
        String headers = "HTTP/1.1 " + code + " Error\r\n" +
                "Content-Type: text/plain; charset=utf-8\r\n" +
                "Content-Length: " + body.length + "\r\n" +
                "Connection: close\r\n\r\n";
        out.write(headers.getBytes(StandardCharsets.US_ASCII));
        out.write(body);
        out.flush();
    }

    private String guessMime(String path) {
        String p = path.toLowerCase();
        if (p.endsWith(".html")) return "text/html; charset=utf-8";
        if (p.endsWith(".js") || p.endsWith(".mjs")) return "application/javascript; charset=utf-8";
        if (p.endsWith(".css")) return "text/css; charset=utf-8";
        if (p.endsWith(".wasm")) return "application/wasm";
        if (p.endsWith(".json")) return "application/json; charset=utf-8";
        if (p.endsWith(".svg")) return "image/svg+xml";
        if (p.endsWith(".png")) return "image/png";
        return "application/octet-stream";
    }
}
