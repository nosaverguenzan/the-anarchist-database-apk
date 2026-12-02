package org.nosaverguenzan.adb;
import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.os.*;
import android.print.*;
import android.provider.OpenableColumns;
import android.webkit.*;
import android.widget.Toast;
import androidx.appcompat.app.AppCompatActivity;
import com.chaquo.python.*;
import com.chaquo.python.android.AndroidPlatform;
import java.io.*;
import java.net.*;
import java.util.zip.GZIPInputStream;

public class MainActivity extends AppCompatActivity {
    private WebView w;
    private ValueCallback<Uri[]> cb;

    protected void onCreate(Bundle b) {
        super.onCreate(b);
        w = new WebView(this);
        w.getSettings().setJavaScriptEnabled(true);
        w.getSettings().setDomStorageEnabled(true);
        w.setWebViewClient(new WebViewClient() {
            @Override
            public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                runOnUiThread(() -> {
                    try { if (w != null) w.destroy(); } catch (Throwable ignored) {}
                    recreate();
                });
                return true;
            }
            @Override
            public void onReceivedError(WebView view, WebResourceRequest req, WebResourceError err) {
                if (req != null && req.isForMainFrame()) {
                    view.postDelayed(() -> view.loadUrl("http://127.0.0.1:8080"), 600);
                }
            }
        });
        w.addJavascriptInterface(new Object() {
            @JavascriptInterface
            public void abrirSelectorCartucho() {
                Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("*/*");
                startActivityForResult(i, 1002);
            }
            @JavascriptInterface
            public void imprimirPdf(String t, String htmlDoc) {
                runOnUiThread(() -> {
                    WebView pw = new WebView(MainActivity.this);
                    pw.setWebViewClient(new WebViewClient() {
                        public void onPageFinished(WebView view, String url) {
                            PrintManager pm = (PrintManager) getSystemService(Context.PRINT_SERVICE);
                            String j = (t != null && !t.isEmpty()) ? t : "Obra_ADB";
                            pm.print(j, view.createPrintDocumentAdapter(j), new PrintAttributes.Builder().build());
                        }
                    });
                    pw.loadDataWithBaseURL(null, htmlDoc, "text/html", "UTF-8", null);
                });
            }
        }, "AndroidNativo");
        w.setDownloadListener((url, ua, cd, mt, len) -> new Thread(() -> {
            try {
                String fn = URLUtil.guessFileName(url, cd, mt);
                if (cd != null && cd.contains("filename=\"")) {
                    int s = cd.indexOf("filename=\"") + 10, e = cd.indexOf("\"", s);
                    if (e > s) fn = cd.substring(s, e);
                }
                File dl = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS);
                dl.mkdirs();
                File out = new File(dl, fn);
                try (InputStream in = new URL(url).openStream(); FileOutputStream fo = new FileOutputStream(out)) {
                    byte[] buf = new byte[65536]; int r;
                    while ((r = in.read(buf)) != -1) fo.write(buf, 0, r);
                }
                if (!fn.endsWith(".cat.sqlite")) {
    try {
        File cfgF = new File(new File(getFilesDir(), "ecosistema_demotico"), "config_nodo.json");
        String cfg = cfgF.exists() ? new String(java.nio.file.Files.readAllBytes(cfgF.toPath()), "UTF-8") : "{}";
        if (cfg.contains("\"cartucho_activo\"")) {
            cfg = cfg.replaceAll("\"cartucho_activo\"\\s*:\\s*\"[^\"]*\"", "\"cartucho_activo\": \"" + fn + "\"");
        } else {
            cfg = "{\"cartucho_activo\": \"" + fn + "\"}";
        }
        java.nio.file.Files.write(cfgF.toPath(), cfg.getBytes("UTF-8"));
    } catch (Exception ignored) {}
}
final String ok = fn;
                runOnUiThread(() -> Toast.makeText(this, "Guardado en Descargas: " + ok, Toast.LENGTH_LONG).show());
            } catch (Throwable ex) {
                runOnUiThread(() -> Toast.makeText(this, "Error descarga: " + ex.getMessage(), Toast.LENGTH_LONG).show());
            }
        }).start());
        w.setWebChromeClient(new WebChromeClient() {
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> fcb, FileChooserParams p) {
                cb = fcb; startActivityForResult(p.createIntent(), 1001); return true;
            }
        });
        setContentView(w);
        w.loadData("<body style='background:#000;color:#fff;font-family:monospace;padding:24px'><h3>Iniciando motor Python...</h3></body>", "text/html", "UTF-8");
        new Thread(() -> {
            try {
                if (!Python.isStarted()) Python.start(new AndroidPlatform(this));
                File d = new File(getFilesDir(), "ecosistema_demotico");
                new File(d, "db").mkdirs(); new File(d, "cartuchos").mkdirs();
                File f = new File(getFilesDir(), "b.txt");
                try (FileWriter fw = new FileWriter(f)) { fw.write(d.getAbsolutePath()); }
                String p = f.getAbsolutePath();
                new Thread(() -> {
                    try { Python.getInstance().getModule("src.app_offline").callAttr("arrancar_android", p); }
                    catch (Throwable e) { runOnUiThread(() -> w.loadData("<pre>" + android.util.Log.getStackTraceString(e) + "</pre>", "text/html", "UTF-8")); }
                }).start();
                for (int i = 0; i < 40; i++) {
                    try (Socket s = new Socket("127.0.0.1", 8080)) {
                        runOnUiThread(() -> w.loadUrl("http://127.0.0.1:8080")); return;
                    } catch (Exception ignored) { Thread.sleep(250); }
                }
            } catch (Throwable t) { runOnUiThread(() -> w.loadData("<pre>" + android.util.Log.getStackTraceString(t) + "</pre>", "text/html", "UTF-8")); }
        }).start();
    }

    protected void onActivityResult(int q, int s, Intent d) {
        super.onActivityResult(q, s, d);
        if (q == 1001 && cb != null) { cb.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(s, d)); cb = null; }
        else if (q == 1002 && s == RESULT_OK && d != null && d.getData() != null) {
            Uri uri = d.getData();
            runOnUiThread(() -> w.evaluateJavascript("setEstado('lbl-imp-cart','st-wait');document.getElementById('imp-out').textContent='Copiando cartucho...';", null));
            new Thread(() -> {
                try {
                    String name = "cartucho.sqlite";
                    try (Cursor c = getContentResolver().query(uri, null, null, null, null)) {
                        if (c != null && c.moveToFirst() && c.getColumnIndex(OpenableColumns.DISPLAY_NAME) >= 0)
                            name = c.getString(c.getColumnIndex(OpenableColumns.DISPLAY_NAME));
                    }
                    File dir = new File(new File(getFilesDir(), "ecosistema_demotico"), "cartuchos"); dir.mkdirs();
                    boolean gz = name.endsWith(".gz");
                    String fn = gz ? name.substring(0, name.length() - 3) : name;
                    if (fn.equals("catalogo_obras.sqlite")) {
    String act = "cerebro_demotico.sqlite";
    try {
        String cfg = new String(java.nio.file.Files.readAllBytes(new File(new File(getFilesDir(), "ecosistema_demotico"), "config_nodo.json").toPath()), "UTF-8");
        int k = cfg.indexOf("\"cartucho_activo\"");
        if (k >= 0) { int q1 = cfg.indexOf("\"", k + 17) + 1; int q2 = cfg.indexOf("\"", q1); if (q2 > q1) act = cfg.substring(q1, q2); }
    } catch (Exception ignored) {}
    fn = act.replace(".sqlite", ".cat.sqlite");
}
                    try (InputStream rIn = getContentResolver().openInputStream(uri);
                         InputStream in = gz ? new GZIPInputStream(rIn, 65536) : rIn;
                         OutputStream out = new BufferedOutputStream(new FileOutputStream(new File(dir, fn)), 65536)) {
                        byte[] buf = new byte[65536]; int r;
                        while ((r = in.read(buf)) != -1) out.write(buf, 0, r);
                    }
                    if (!fn.endsWith(".cat.sqlite")) {
    try {
        File cfgF = new File(new File(getFilesDir(), "ecosistema_demotico"), "config_nodo.json");
        String cfg = cfgF.exists() ? new String(java.nio.file.Files.readAllBytes(cfgF.toPath()), "UTF-8") : "{}";
        if (cfg.contains("\"cartucho_activo\"")) {
            cfg = cfg.replaceAll("\"cartucho_activo\"\\s*:\\s*\"[^\"]*\"", "\"cartucho_activo\": \"" + fn + "\"");
        } else {
            cfg = "{\"cartucho_activo\": \"" + fn + "\"}";
        }
        java.nio.file.Files.write(cfgF.toPath(), cfg.getBytes("UTF-8"));
    } catch (Exception ignored) {}
}
final String ok = fn;
                    runOnUiThread(() -> w.evaluateJavascript("setEstado('lbl-imp-cart','st-ok');document.getElementById('imp-out').textContent='Éxito: " + ok + "';setTimeout(()=>location.reload(),900);", null));
                } catch (Throwable ex) {
                    runOnUiThread(() -> w.evaluateJavascript("setEstado('lbl-imp-cart','st-err');document.getElementById('imp-out').textContent='Error';", null));
                }
            }).start();
        }
    }
    @Override
    protected void onResume() {
        super.onResume();
        if (w != null) {
            w.onResume();
            String u = w.getUrl();
            if (u == null || u.isEmpty() || u.equals("about:blank")) {
                w.loadUrl("http://127.0.0.1:8080");
            }
        }
    }

    public void onBackPressed() { if (w != null && w.canGoBack()) w.goBack(); else super.onBackPressed(); }
}
