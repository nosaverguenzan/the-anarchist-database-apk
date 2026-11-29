package org.nosaverguenzan.adb;

import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import androidx.appcompat.app.AppCompatActivity;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import java.io.File;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;

public class MainActivity extends AppCompatActivity {
    private WebView webView;
    private ValueCallback<Uri[]> filePathCallback;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        webView = new WebView(this);
        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        webView.setWebViewClient(new WebViewClient());
        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView wv, ValueCallback<Uri[]> cb, FileChooserParams params) {
                filePathCallback = cb;
                startActivityForResult(params.createIntent(), 1001);
                return true;
            }
        });
        setContentView(webView);
        webView.loadData("<html><body style=\"background:#000;color:#fff;font-family:monospace;padding:24px\"><h3>Iniciando The Anarchist Database...</h3></body></html>", "text/html", "UTF-8");

        try {
            if (!Python.isStarted()) Python.start(new AndroidPlatform(this));
            File baseDir = new File(getFilesDir(), "ecosistema_demotico");
            new File(baseDir, "db").mkdirs();
            new File(baseDir, "cartuchos").mkdirs();
            File flag = new File(getFilesDir(), "adb_base.txt");
            try (FileOutputStream fos = new FileOutputStream(flag)) {
                fos.write(baseDir.getAbsolutePath().getBytes(StandardCharsets.UTF_8));
            }
            final String flagPath = flag.getAbsolutePath();
            new Thread(() -> {
                try {
                    Python py = Python.getInstance();
                    py.getModule("src.app_offline").callAttr("arrancar_android", flagPath);
                } catch (Throwable e) {
                    final String err = android.util.Log.getStackTraceString(e);
                    runOnUiThread(() -> webView.loadData("<pre style=\"color:#f55;background:#000;padding:12px\">" + err + "</pre>", "text/html", "UTF-8"));
                }
            }).start();
            webView.postDelayed(() -> webView.loadUrl("http://127.0.0.1:8080"), 1500);
        } catch (Throwable t) {
            webView.loadData("<pre style=\"color:#f55;background:#000;padding:12px\">" + android.util.Log.getStackTraceString(t) + "</pre>", "text/html", "UTF-8");
        }
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == 1001 && filePathCallback != null) {
            filePathCallback.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(res, data));
            filePathCallback = null;
        }
    }
}
