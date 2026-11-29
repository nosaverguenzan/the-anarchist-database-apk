package org.nosaverguenzan.adb;
import android.content.Intent;
import android.net.Uri;
import android.os.*;
import android.webkit.*;
import androidx.appcompat.app.AppCompatActivity;
import com.chaquo.python.*;
import com.chaquo.python.android.AndroidPlatform;
import java.io.*;
import java.net.*;

public class MainActivity extends AppCompatActivity {
    private WebView w;
    private ValueCallback<Uri[]> cb;

    protected void onCreate(Bundle b) {
        super.onCreate(b);
        w = new WebView(this);
        w.getSettings().setJavaScriptEnabled(true);
        w.getSettings().setDomStorageEnabled(true);
        w.setWebViewClient(new WebViewClient());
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
        }
    }

    public void onBackPressed() {
        if (w != null && w.canGoBack()) w.goBack();
        else super.onBackPressed();
    }
}
