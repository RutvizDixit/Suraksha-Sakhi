package `in`.surakshasakhi.app

import android.annotation.SuppressLint
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.OpenableColumns
import android.provider.Settings
import android.webkit.WebChromeClient
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.net.URLEncoder
import kotlin.concurrent.thread

/**
 * MainActivity hosts the Suraksha Sakhi portal and acts as the Android System Share Sheet
 * receiver (ACTION_SEND / ACTION_VIEW) for Play Store links, selected text, and PDF/TXT/HTML files.
 */
class MainActivity : AppCompatActivity() {

    private lateinit var webView: WebView
    private val httpClient = OkHttpClient()

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        webView = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            webViewClient = WebViewClient()
            webChromeClient = WebChromeClient()
        }
        setContentView(webView)

        handleIncomingIntent(intent)
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleIncomingIntent(intent)
    }

    private fun handleIncomingIntent(intent: Intent?) {
        val baseUrl = BuildConfig.PORTAL_BASE_URL.trimEnd('/')
        if (intent == null) {
            webView.loadUrl(baseUrl)
            return
        }

        when (intent.action) {
            Intent.ACTION_SEND -> {
                val sharedText = intent.getStringExtra(Intent.EXTRA_TEXT)
                val sharedUri: Uri? = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                    intent.getParcelableExtra(Intent.EXTRA_STREAM, Uri::class.java)
                } else {
                    @Suppress("DEPRECATION")
                    intent.getParcelableExtra(Intent.EXTRA_STREAM)
                }

                when {
                    sharedUri != null -> handleSharedFileUri(sharedUri, baseUrl)
                    !sharedText.isNullOrBlank() -> {
                        val encoded = URLEncoder.encode(sharedText, "UTF-8")
                        webView.loadUrl("$baseUrl/?share=$encoded")
                    }
                    else -> webView.loadUrl(baseUrl)
                }
            }
            Intent.ACTION_VIEW -> {
                val dataUri = intent.data
                if (dataUri != null && dataUri.scheme == "content") {
                    handleSharedFileUri(dataUri, baseUrl)
                } else if (dataUri != null) {
                    val encoded = URLEncoder.encode(dataUri.toString(), "UTF-8")
                    webView.loadUrl("$baseUrl/?share=$encoded")
                } else {
                    webView.loadUrl(baseUrl)
                }
            }
            else -> webView.loadUrl(baseUrl)
        }
    }

    /**
     * Reads a shared file from Android's content resolver, sends it to /api/extract-pdf,
     * and opens the portal directly into analysis (Steps 4-7) without manual copy-paste.
     */
    private fun handleSharedFileUri(uri: Uri, baseUrl: String) {
        Toast.makeText(this, "Sending document to Suraksha Sakhi…", Toast.LENGTH_SHORT).show()
        thread {
            try {
                val fileName = queryDisplayName(uri) ?: "shared_policy.pdf"
                val mimeType = contentResolver.getType(uri) ?: "application/pdf"
                val bytes = contentResolver.openInputStream(uri)?.use { it.readBytes() }
                    ?: throw IllegalStateException("Cannot read shared file stream.")

                val body = MultipartBody.Builder()
                    .setType(MultipartBody.FORM)
                    .addFormDataPart(
                        "file",
                        fileName,
                        bytes.toRequestBody(mimeType.toMediaTypeOrNull())
                    )
                    .build()

                val extractReq = Request.Builder()
                    .url("$baseUrl/api/extract-pdf")
                    .post(body)
                    .build()

                val extractResp = httpClient.newCall(extractReq).execute()
                val extractJson = JSONObject(extractResp.body?.string() ?: "{}")
                if (!extractResp.isSuccessful) {
                    throw IllegalStateException(extractJson.optString("detail", "Extraction failed"))
                }

                val cleanedText = extractJson.getString("cleaned_text")
                val encodedText = URLEncoder.encode(cleanedText.take(6000), "UTF-8")
                runOnUiThread {
                    webView.loadUrl("$baseUrl/?share=$encodedText")
                }
            } catch (ex: Exception) {
                runOnUiThread {
                    Toast.makeText(this, "Could not process shared file: ${ex.message}", Toast.LENGTH_LONG).show()
                    webView.loadUrl(baseUrl)
                }
            }
        }
    }

    private fun queryDisplayName(uri: Uri): String? {
        contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { cursor ->
            if (cursor.moveToFirst()) {
                val idx = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                if (idx >= 0) return cursor.getString(idx)
            }
        }
        return null
    }

    fun startFloatingCompanionIfPermitted() {
        if (!Settings.canDrawOverlays(this)) {
            val permIntent = Intent(
                Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                Uri.parse("package:$packageName")
            )
            startActivity(permIntent)
            return
        }
        startService(Intent(this, FloatingSakhiService::class.java))
    }
}
