package org.nosaverguenzan.adb;
import android.os.*;
import android.webkit.*;
import androidx.appcompat.app.AppCompatActivity;
import com.chaquo.python.*;
import com.chaquo.python.android.AndroidPlatform;
import java.io.*;

public class MainActivity extends AppCompatActivity {
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        WebView w = new WebView(this);
        w.getSettings().setJavaScriptEnabled(true);
        w.getSettings().setDomStorageEnabled(true);
        w.setWebViewClient(new WebViewClient());
        setContentView(w);
        try {
            if (!Python.isStarted()) Python.start(new AndroidPlatform(this));
            File d = new File(getFilesDir(), "ecosistema_demotico");
            new File(d, "db").mkdirs();
            new File(d, "cartuchos").mkdirs();
            File f = new File(getFilesDir(), "b.txt");
            try (FileWriter fw = new FileWriter(f)) { fw.write(d.getAbsolutePath()); }
            String p = f.getAbsolutePath();
            new Thread(() -> {
                try { Python.getInstance().getModule("src.app_offline").callAttr("arrancar_android", p); }
                catch (Throwable e) { runOnUiThread(() -> w.loadData("<pre>" + e + "</pre>", "text/html", "UTF-8")); }
            }).start();
            w.postDelayed(() -> w.loadUrl("http://127.0.0.1:8080"), 1500);
        } catch (Throwable t) { w.loadData("<pre>" + t + "</pre>", "text/html", "UTF-8"); }
    }
}
