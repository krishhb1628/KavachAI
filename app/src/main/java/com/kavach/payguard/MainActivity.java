package com.kavach.payguard;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.util.Log;
import android.view.WindowManager;
import android.webkit.ConsoleMessage;
import android.webkit.JavascriptInterface;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import java.util.Locale;

/**
 * PayGuard UPI — WebView shell for the interactive prototype in index.html.
 *
 * Two things the browser cannot do for this prototype are handled natively:
 *  - the scam-call script is spoken with the Android TextToSpeech engine
 *    (Android WebView has no Web Speech API), driven from JavaScript through
 *    the {@code KavachTts} bridge;
 *  - the KavachAI scoring API host is chosen per target and can be switched
 *    in-app through the {@code KavachNative} bridge:
 *      emulator -> http://10.0.2.2:8765   (host machine alias)
 *      usb      -> http://127.0.0.1:8765  (needs: adb reverse tcp:8765 tcp:8765)
 *      lan      -> http://192.168.1.100:8765 (edit LAN_BASE for your PC's IP)
 */
public class MainActivity extends Activity {

    private static final String TAG = "PayGuard";

    private static final String ASSET_URL = "file:///android_asset/index.html";
    private static final String EMULATOR_BASE = "http://10.0.2.2:8765";
    private static final String USB_BASE = "http://127.0.0.1:8765";
    private static final String LAN_BASE = "http://192.168.1.100:8765";

    private static final String PREFS = "payguard_prefs";
    private static final String PREF_MODE = "api_mode";
    private static final String MODE_EMULATOR = "emulator";
    private static final String MODE_USB = "usb";
    private static final String MODE_LAN = "lan";
    private static final String MODES_JSON = "[\"emulator\",\"usb\",\"lan\"]";

    private WebView webView;
    private TextToSpeech tts;
    private volatile boolean ttsReady;
    private volatile String apiMode = MODE_EMULATOR;

    @SuppressLint("SetJavaScriptEnabled")
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);

        apiMode = resolveMode(getIntent());

        webView = new WebView(this);
        webView.setBackgroundColor(0xFF070B14);
        setContentView(webView);

        WebSettings settings = webView.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(true);
        settings.setAllowContentAccess(true);
        // The page is loaded from file:///android_asset, so allow it to reach
        // the local scoring API (CORS is already open on kavach_api.py).
        settings.setAllowFileAccessFromFileURLs(true);
        settings.setAllowUniversalAccessFromFileURLs(true);
        settings.setLoadsImagesAutomatically(true);
        settings.setMediaPlaybackRequiresUserGesture(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_ALWAYS_ALLOW);

        webView.addJavascriptInterface(new NativeBridge(), "KavachNative");
        webView.addJavascriptInterface(new TtsBridge(), "KavachTts");

        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String scheme = uri.getScheme() == null ? "" : uri.getScheme();
                if (scheme.equals("file")) {
                    return false;
                }
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, uri));
                } catch (Exception ignored) {
                    Log.w(TAG, "No activity for " + uri);
                }
                return true;
            }
        });

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onConsoleMessage(ConsoleMessage message) {
                Log.d(TAG, "console " + message.lineNumber() + ": " + message.message());
                return true;
            }
        });

        webView.loadUrl(ASSET_URL);
        initTts();
    }

    // ---------------------------------------------------------------- API mode

    private boolean isValidMode(String mode) {
        return MODE_EMULATOR.equals(mode) || MODE_USB.equals(mode) || MODE_LAN.equals(mode);
    }

    private String baseFor(String mode) {
        if (MODE_USB.equals(mode)) {
            return USB_BASE;
        }
        if (MODE_LAN.equals(mode)) {
            return LAN_BASE;
        }
        return EMULATOR_BASE;
    }

    private String resolveMode(Intent intent) {
        if (intent != null && intent.hasExtra("apiMode")) {
            String forced = intent.getStringExtra("apiMode");
            if (forced != null) {
                forced = forced.trim().toLowerCase(Locale.ROOT);
            }
            if (isValidMode(forced)) {
                saveMode(forced);
                return forced;
            }
        }
        String saved = getSharedPreferences(PREFS, MODE_PRIVATE).getString(PREF_MODE, null);
        if (isValidMode(saved)) {
            return saved;
        }
        return isProbablyEmulator() ? MODE_EMULATOR : MODE_USB;
    }

    private void saveMode(String mode) {
        SharedPreferences prefs = getSharedPreferences(PREFS, MODE_PRIVATE);
        prefs.edit().putString(PREF_MODE, mode).apply();
    }

    private static boolean isProbablyEmulator() {
        String fingerprint = Build.FINGERPRINT == null ? "" : Build.FINGERPRINT.toLowerCase(Locale.ROOT);
        String model = Build.MODEL == null ? "" : Build.MODEL.toLowerCase(Locale.ROOT);
        String product = Build.PRODUCT == null ? "" : Build.PRODUCT.toLowerCase(Locale.ROOT);
        String hardware = Build.HARDWARE == null ? "" : Build.HARDWARE.toLowerCase(Locale.ROOT);
        return fingerprint.startsWith("generic")
                || fingerprint.contains("emulator")
                || model.contains("emulator")
                || model.contains("android sdk built for")
                || product.contains("sdk")
                || product.contains("emulator")
                || hardware.contains("goldfish")
                || hardware.contains("ranchu");
    }

    private class NativeBridge {
        @JavascriptInterface
        public String apiBase() {
            return baseFor(apiMode);
        }

        @JavascriptInterface
        public String apiMode() {
            return apiMode;
        }

        @JavascriptInterface
        public String apiModes() {
            return MODES_JSON;
        }

        @JavascriptInterface
        public String setApiMode(String mode) {
            String wanted = mode == null ? "" : mode.trim().toLowerCase(Locale.ROOT);
            if (!isValidMode(wanted)) {
                return baseFor(apiMode);
            }
            apiMode = wanted;
            saveMode(wanted);
            Log.i(TAG, "API mode -> " + wanted + " (" + baseFor(wanted) + ")");
            return baseFor(wanted);
        }

        @JavascriptInterface
        public String lanBase() {
            return LAN_BASE;
        }

        @JavascriptInterface
        public String device() {
            return Build.MANUFACTURER + " " + Build.MODEL + (isProbablyEmulator() ? " (emulator)" : "");
        }
    }

    // ---------------------------------------------------------------- TTS voice

    private void initTts() {
        tts = new TextToSpeech(this, status -> {
            if (status != TextToSpeech.SUCCESS || tts == null) {
                Log.w(TAG, "TextToSpeech unavailable (status " + status + ")");
                ttsReady = false;
                return;
            }
            int language = tts.setLanguage(new Locale("en", "IN"));
            if (language == TextToSpeech.LANG_MISSING_DATA || language == TextToSpeech.LANG_NOT_SUPPORTED) {
                language = tts.setLanguage(Locale.UK);
            }
            if (language == TextToSpeech.LANG_MISSING_DATA || language == TextToSpeech.LANG_NOT_SUPPORTED) {
                tts.setLanguage(Locale.US);
            }
            tts.setPitch(0.82f);
            tts.setSpeechRate(0.97f);
            tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                @Override
                public void onStart(String utteranceId) {
                }

                @Override
                public void onDone(String utteranceId) {
                    signalLineDone();
                }

                @Override
                public void onError(String utteranceId) {
                    signalLineDone();
                }
            });
            ttsReady = true;
            Log.i(TAG, "TextToSpeech ready");
        });
    }

    /** Tells the page the current script line finished so it can advance. */
    private void signalLineDone() {
        runOnUiThread(() -> {
            if (webView != null) {
                webView.evaluateJavascript("window.kavachTtsDone&&window.kavachTtsDone()", null);
            }
        });
    }

    private class TtsBridge {
        @JavascriptInterface
        public boolean available() {
            return ttsReady;
        }

        @JavascriptInterface
        public void speak(String text) {
            String line = text == null ? "" : text;
            if (!ttsReady || tts == null) {
                // Let the page keep moving even if the engine never came up.
                new android.os.Handler(getMainLooper()).postDelayed(
                        MainActivity.this::signalLineDone, 2500);
                return;
            }
            tts.speak(line, TextToSpeech.QUEUE_FLUSH, null, "scam-line");
        }

        @JavascriptInterface
        public void stop() {
            if (ttsReady && tts != null) {
                tts.stop();
            }
        }
    }

    // ------------------------------------------------------------ lifecycle

    @Override
    public void onConfigurationChanged(Configuration newConfig) {
        super.onConfigurationChanged(newConfig);
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (webView != null) {
            webView.onResume();
        }
    }

    @Override
    protected void onPause() {
        if (webView != null) {
            webView.onPause();
        }
        super.onPause();
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
            return;
        }
        super.onBackPressed();
    }

    @Override
    protected void onDestroy() {
        if (tts != null) {
            tts.stop();
            tts.shutdown();
        }
        if (webView != null) {
            webView.removeJavascriptInterface("KavachNative");
            webView.removeJavascriptInterface("KavachTts");
            webView.destroy();
            webView = null;
        }
        super.onDestroy();
    }
}
