package dev.mihrab.android;

import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.webkit.CookieManager;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.security.GeneralSecurityException;
import java.security.KeyStore;
import java.util.Collections;
import javax.crypto.KeyGenerator;
import javax.crypto.Mac;

/** The key the page encrypts its secrets with, a GitHub sign-in among them, before it keeps them. Without one it keeps them in memory only, and a page that is opened again has lost them. */
final class Secrets {
    private static final String PATH = "mihrab-secret-key";

    private Secrets() { }

    /** The page asks this address for its key: see readCookie in the web workbench. */
    static void offer(String base) { CookieManager.getInstance().setCookie(base, "vscode-secret-key-path=/" + PATH + "; path=/; SameSite=Strict"); }

    /** The answer to that request, or null for any other. An error is asked again by the page, and what it kept stays. */
    static WebResourceResponse answer(WebResourceRequest r, String base) {
        if (!r.getUrl().toString().equals(base + PATH)) return null;
        byte[] key = new byte[0]; int code = 200; String said = "OK";
        try { if ("POST".equals(r.getMethod())) key = key(); else { code = 405; said = "Method Not Allowed"; } }
        // The key store throws ProviderException, a RuntimeException, when the phone's own part of it fails; out of here it would close the app.
        catch (GeneralSecurityException | IOException | RuntimeException e) { code = 500; said = "Internal Server Error"; }
        return new WebResourceResponse("application/octet-stream", null, code, said, Collections.singletonMap("Cache-Control", "no-store"), new ByteArrayInputStream(key));
    }

    /** The same 32 bytes every time, from a key that never leaves the system's key store, so that the app's files alone do not open the secrets. */
    private static synchronized byte[] key() throws GeneralSecurityException, IOException {
        KeyStore store = KeyStore.getInstance("AndroidKeyStore"); store.load(null);
        if (!store.containsAlias(PATH)) {
            KeyGenerator made = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_HMAC_SHA256, "AndroidKeyStore");
            made.init(new KeyGenParameterSpec.Builder(PATH, KeyProperties.PURPOSE_SIGN).build()); made.generateKey();
        }
        Mac mac = Mac.getInstance("HmacSHA256"); mac.init(store.getKey(PATH, null));
        return mac.doFinal(new byte[]{1});
    }
}
