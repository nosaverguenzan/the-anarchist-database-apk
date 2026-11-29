package org.nosaverguenzan.adb;
import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.*;
import android.provider.OpenableColumns;
import android.webkit.*;
import androidx.appcompat.app.AppCompatActivity;
import com.chaquo.python.*;
import com.chaquo.python.android.AndroidPlatform;
import java.io.*;
import java.net.*;
import java.util.zip.GZIPInputStream;

public class MainActivity extends AppCompatActivity {
    private WebView w;
    private ValueCallback<Uri[]> cb;
    private boolean modoCartucho = false;

    protected void onCreate(Bundle b) {
        super.onCreate(b);
        w = new WebView(this);
        w.getSettings().setJavaScriptEnabled(true);
        w.getSettings().setDomStorageEnabled(true);
        w.setWebViewClient(new WebViewClient());
        w.addJavascriptInterface(new Object() {
            @JavascriptInterface
            public void abrirSelectorCartucho() {
                modoCartucho = true;
                Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                i.addCategory(Intent.CATEGORY_OPENABLE);
                i.setType("*/*");
                startActivityForResult(i, 1002);
            }
        }, "AndroidNativo");
        w.setWebChromeClient(new WebChromeClient() {
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> fcb, FileChooserParams p) {
                cb = fcb;
                startActivityForResult(p.createIntent(), 1001);
                return true;
            }
        });
        setContentView(w);
        w.loadData("<body style='background:#000;color:#fff;font-family:monospace;padding:24px'><h3>Iniciando motor Python...</h3></body>", "text/html", "UTF-8");
        new Thread(() -> {
            try {
                if (!Python.isStarted()) Python.start(new AndroidPlatform(MainActivity.this));
                File d = new File(getFilesDir(), "ecosistema_demotico");
                new File(d, "db").mkdirs();
                new File(d, "cartuchos").mkdirs();
                File f = new File(getFilesDir(), "b.txt");
                try (FileWriter fw = new FileWriter(f)) { fw.write(d.getAbsolutePath()); }
                String p = f.getAbsolutePath();
                new Thread(() -> {
                    try { Python.getInstance().getModule("src.app_offline").callAttr("arrancar_android", p); }
                    catch (Throwable e) { runOnUiThread(() -> w.loadData("<pre>" + android.util.Log.getStackTraceString(e) + "</pre>", "text/html", "UTF-8")); }
                }).start();
                for (int i = 0; i < 40; i++) {
                    try (Socket s = new Socket("127.0.0.1", 8080)) {
                        runOnUiThread(() -> w.loadUrl("http://127.0.0.1:8080"));
                        return;
                    } catch (Exception ignored) { Thread.sleep(250); }
                }
            } catch (Throwable t) { runOnUiThread(() -> w.loadData("<pre>" + android.util.Log.getStackTraceString(t) + "</pre>", "text/html", "UTF-8")); }
        }).start();
    }

    protected void onActivityResult(int q, int s, Intent d) {
        super.onActivityResult(q, s, d);
        if (q == 1001 && cb != null) {
            cb.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(s, d));
            cb = null;
        } else if (q == 1002 && s == RESULT_OK && d != null && d.getData() != null) {
            Uri uri = d.getData();
            runOnUiThread(() -> w.evaluateJavascript("setEstado('lbl-imp-cart','st-wait');document.getElementById('imp-out').textContent='Copiando cartucho al almacenamiento interno...';", null));
            new Thread(() -> {
                try {
                    String name = "cartucho_importado.sqlite";
                    try (Cursor c = getContentResolver().query(uri, null, null, null, null)) {
                        if (c != null && c.moveToFirst()) {
                            int idx = c.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                            if (idx >= 0) name = c.getString(idx);
                        }
                    }
                    File destDir = new File(new File(getFilesDir(), "ecosistema_demotico"), "cartuchos");
                    destDir.mkdirs();
                    boolean esGz = name.endsWith(".gz");
                    String finalName = esGz ? name.substring(0, name.length() - 3) : name;
                    if (finalName.equals("catalogo_obras.sqlite")) finalName = "cerebro_demotico.cat.sqlite";
                    File outFile = new File(destDir, finalName);
                    try (InputStream rawIn = getContentResolver().openInputStream(uri);
                         InputStream in = esGz ? new GZIPInputStream(rawIn, 65536) : rawIn;
                         OutputStream out = new BufferedOutputStream(new FileOutputStream(outFile), 65536)) {
                        byte[] buf = new byte[65536];
                        int r;
                        while ((r = in.read(buf)) != -1) out.write(buf, 0, r);
                    }
                    final String okName = finalName;
                    runOnUiThread(() -> w.evaluateJavascript("setEstado('lbl-imp-cart','st-ok');document.getElementById('imp-out').textContent='Éxito: " + okName + " importado. Recargando...';setTimeout(()=>location.reload(),900);", null));
                } catch (Throwable ex) {
                    final String msg = ex.getMessage() != null ? ex.getMessage().replace("'", "") : "Error de lectura";
                    runOnUiThread(() -> w.evaluateJavascript("setEstado('lbl-imp-cart','st-err');document.getElementById('imp-out').textContent='Error: " + msg + "';", null));
                }
            }).start();
        }
    }

    public void onBackPressed() {
        if (w != null && w.canGoBack()) w.goBack();
        else super.onBackPressed();
    }
}
