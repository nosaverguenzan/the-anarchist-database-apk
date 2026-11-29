package org.nosaverguenzan.adb;

import android.app.Activity;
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

public class MainActivity extends AppCompatActivity {
    private WebView webView;
    private ValueCallback<Uri[]> filePathCallback;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        if (!Python.isStarted()) Python.start(new AndroidPlatform(this));
        File baseDir = new File(getFilesDir(), "ecosistema_demotico");
        new File(baseDir, "db").mkdirs();
        new File(baseDir, "cartuchos").mkdirs();
        final String homePath = getFilesDir().getAbsolutePath();

        new Thread(() -> {
            Python py = Python.getInstance();
            py.getModule("os").callAttr("environ").callAttr("__setitem__", "HOME", homePath);
            py.getModule("sys").get("path").callAttr("append", py.getModule("src.app_offline").get("__file__").toString().replace("/app_offline.py", ""));
            py.getModule("src.app_offline").callAttr("arrancar");
        }).start();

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
        webView.postDelayed(() -> webView.loadUrl("http://127.0.0.1:8080"), 1400);
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == 1001 && filePathCallback != null) {
            filePathCallback.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(res, data));
            filePathCallback = null;
        }
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) webView.goBack();
        else super.onBackPressed();
    }
}
