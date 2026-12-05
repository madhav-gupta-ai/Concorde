package app.concorde

import android.annotation.SuppressLint
import android.content.Context
import android.content.Intent
import android.graphics.Color as AndroidColor
import android.net.Uri
import android.os.Bundle
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebResourceResponse
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import kotlinx.serialization.encodeToString

/**
 * A page of our own website inside the app: the game, and the pages the app does not draw itself.
 * Only pages of the server set in the app open here; any other link goes to the browser.
 */
class WebActivity : ComponentActivity() {

    private var web: WebView? = null
    private var problem by mutableStateOf<String?>(null)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val bars = SystemBarStyle.light(AndroidColor.TRANSPARENT, AndroidColor.TRANSPARENT)
        enableEdgeToEdge(bars, bars)
        val server = Prefs.serverUrl(this).trimEnd('/')
        val path = intent.getStringExtra(PATH) ?: "/"
        val title = intent.getStringExtra(TITLE) ?: "Concorde"
        if (server.isBlank()) problem = "This page needs a server. Connect to one in More."
        setContent { ConcordeTheme { Page(server, path, title) } }
    }

    @Composable
    private fun Page(server: String, path: String, title: String) = Column(Modifier.fillMaxSize().background(Paper).safeDrawingPadding()) {
        BackHandler { if (problem == null && web?.canGoBack() == true) web?.goBack() else finish() }
        Row(
            Modifier.fillMaxWidth().padding(start = 16.dp, end = 16.dp).heightIn(min = 52.dp),
            verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Logo()
            Title(title, 18)
            Spacer(Modifier.weight(1f))
            TextLink("Close") { finish() }
        }
        Rule()
        val p = problem
        if (p == null) AndroidView(
            factory = { webView(it, server, path) }, modifier = Modifier.fillMaxSize(),
            onRelease = { web = null; it.destroy() },
        )
        else Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Title("Not available", 24)
            Small(p)
            Box { InkButton("Try again", primary = true, enabled = server.isNotBlank()) { problem = null } }
        }
    }

    @SuppressLint("SetJavaScriptEnabled")             // our own pages need it
    private fun webView(c: Context, server: String, path: String) = WebView(c).apply {
        web = this
        settings.javaScriptEnabled = true
        settings.domStorageEnabled = true             // the site keeps its token there
        settings.allowFileAccess = false
        settings.allowContentAccess = false
        settings.userAgentString = "ConcordeApp"      // ngrok shows its notice page only to browsers
        val host = Uri.parse(server).authority
        webViewClient = object : WebViewClient() {
            override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                if (request.url.authority == host) return false
                openWeb(request.url.toString())
                return true
            }

            override fun onReceivedError(view: WebView, request: WebResourceRequest, error: WebResourceError) {
                if (request.isForMainFrame) problem = "The server cannot be reached."
            }

            override fun onReceivedHttpError(view: WebView, request: WebResourceRequest, answer: WebResourceResponse) {
                if (!request.isForMainFrame) return
                problem = when {
                    answer.responseHeaders?.keys?.any { it.equals("ngrok-error-code", ignoreCase = true) } == true -> "The team server is offline."
                    answer.statusCode == 404 -> "This page is not online yet."
                    else -> "The server answered with error ${answer.statusCode}."
                }
            }
        }
        // The site and the app are then one visitor, so one person cannot rate a note twice by using both.
        val token = Prefs.tokens(c).get()
        if (token == null) loadUrl(server + path)
        else loadDataWithBaseURL(
            "$server/", "<script>localStorage.setItem('concorde-token',${js(token)});location.replace(${js(server + path)})</script>",
            "text/html", "utf-8", null,
        )
    }

    private fun js(text: String) = json.encodeToString(text).replace("<", "\\u003c")

    companion object {
        private const val PATH = "path"
        private const val TITLE = "title"

        /** Where the website puts the game. Until that page exists, the app says it is not online yet. */
        const val GAME = "/game"

        fun intent(c: Context, path: String, title: String): Intent =
            Intent(c, WebActivity::class.java).putExtra(PATH, path).putExtra(TITLE, title)
    }
}
