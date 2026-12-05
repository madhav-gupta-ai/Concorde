package app.concorde

import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.Crossfade
import androidx.compose.foundation.background
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.rememberModalBottomSheetState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.RectangleShape
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalWindowInfo
import androidx.compose.ui.unit.dp
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch
import kotlinx.coroutines.withTimeoutOrNull

/** Opens a link from the server in the browser. Web pages only. */
fun Context.openWeb(url: String) {
    if (Links.isWeb(url)) runCatching { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }
}

/**
 * The card, as a sheet over the app the user came from.
 * Entry points: Share -> Concorde (ACTION_SEND), the bubble (reads the clipboard), the paste box.
 */
class CardActivity : ComponentActivity() {

    private var state by mutableStateOf<CardState>(CardState.Loading)
    private var shared by mutableStateOf(Links.Shared(null, null, null))
    private var offline by mutableStateOf(true)
    private var api by mutableStateOf<ConcordeApi?>(null)
    private var clipboardRequest by mutableIntStateOf(0)
    private var closing by mutableStateOf(false)
    private var job: Job? = null
    private var previous by mutableStateOf<Pair<Links.Shared, CardState>?>(null)      // for the Back button
    private var hidden by mutableStateOf(false)            // while the screen behind the card is read
    private var postBehind by mutableStateOf(false)        // the card was opened over another app

    private val askScreen = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { answer ->
        val permission = answer.data
        if (answer.resultCode == RESULT_OK && permission != null) {
            Prefs.setScreenDeclined(this, false)
            lookupScreen(permission)
        } else Prefs.setScreenDeclined(this, true)         // from now on only when the button is tapped
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        handle(intent)
        setContent { ConcordeTheme { CompositionLocalProvider(LocalApi provides api) { if (!hidden) Sheet() } } }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handle(intent)
    }

    private fun handle(intent: Intent) {
        closing = false
        postBehind = intent.action != ACTION_CHECK
        when (intent.action) {
            Intent.ACTION_SEND -> {
                // A share opens the card at once, and brings the bubble up for next time.
                if (Settings.canDrawOverlays(this)) BubbleService.start(this)
                val text = intent.getCharSequenceExtra(Intent.EXTRA_TEXT)?.toString()
                val subject = intent.getCharSequenceExtra(Intent.EXTRA_SUBJECT)?.toString()
                Problems.saveShare(this, "From: $referrer\nType: ${intent.type}\nSubject: $subject\nText: $text")
                lookup(Links.parse(text ?: subject))
                runCatching { ConcordeApp.offerInShareMenu(this) }
            }
            ACTION_FROM_BUBBLE -> {
                previous = null
                job?.cancel()
                shared = Links.Shared(null, null, null)
                offline = connect().offline
                state = CardState.WaitingForClipboard      // ReadClipboard() takes over from here
                clipboardRequest++
            }
            else -> lookup(Links.parse(intent.getStringExtra(Intent.EXTRA_TEXT)))
        }
    }

    /**
     * Android lets an app read the clipboard only while one of its windows has focus. The sheet is a
     * window of its own, so this must run inside the sheet's content, where LocalWindowInfo is the sheet's.
     */
    @Composable
    private fun ReadClipboard() {
        val window = LocalWindowInfo.current
        LaunchedEffect(clipboardRequest) {
            if (state != CardState.WaitingForClipboard) return@LaunchedEffect
            val text = withTimeoutOrNull(CLIPBOARD_WAIT_MS) {
                snapshotFlow { window.isWindowFocused }.first { it }
                var found = clipboardText()
                while (found == null) {            // focus can reach us slightly before the clipboard service
                    delay(100)
                    found = clipboardText()
                }
                found
            }
            when (val clip = Links.fromClipboard(text)) {
                is Links.Clip.Send -> lookup(Links.parse(clip.url))
                is Links.Clip.Confirm -> state = CardState.ConfirmText(clip.text)
                Links.Clip.Nothing -> state = CardState.NothingToCheck
            }
        }
    }

    private fun clipboardText(): String? {
        val item = getSystemService(ClipboardManager::class.java).primaryClip
            ?.takeIf { it.itemCount > 0 }?.getItemAt(0) ?: return null
        return item.text?.toString() ?: item.uri?.toString()?.takeIf(Links::isWeb)
    }

    private fun connect() = ConcordeApi.from(this).also { api = it }

    private fun lookup(s: Links.Shared) {
        previous = null
        shared = s
        val api = connect()
        offline = api.offline
        if (s.url == null && s.text == null) {
            job?.cancel()
            state = CardState.NothingToCheck
            return
        }
        run("Checking a post", retry = { lookup(s) }) {
            val r = api.resolve(s)
            // A link without a note: look at the post itself. Asked by itself only until the user says no once.
            if (r.story == null && s.url != null && postBehind && !Prefs.screenDeclined(this)) askScreen.launch(ScreenReader.question(this))
            CardState.Loaded(r.story, r.cards, similar = r.similar)
        }
    }

    /** Steps aside, reads the post's text on the phone, and asks the server for the closest notes. */
    private fun lookupScreen(permission: Intent) {
        val api = connect()
        hidden = true
        run("Reading the screen", retry = { askScreen.launch(ScreenReader.question(this)) }) {
            val texts = try { ScreenReader.read(this, permission) } finally { hidden = false }
            var best: CardState.Loaded? = null
            for (text in texts) {
                val r = api.resolve(Links.Shared(null, text, shared.platform), report = false)
                val notes = r.cards.filter { it.type == "note" }
                val near = r.similar.ifEmpty { r.story?.takeIf { notes.isNotEmpty() }?.let { listOf(Similar(it, r.match.score, "rewording", notes)) }.orEmpty() }
                val found = CardState.Loaded(null, listOf(Card("none")), similar = near, screenText = text)
                if (best == null || (near.firstOrNull()?.score ?: 0.0) > (best.similar.firstOrNull()?.score ?: 0.0)) best = found
                if (near.any { it.match != null }) break
            }
            best ?: CardState.Loaded(null, listOf(Card("none")), screenFailed = true)
        }
    }

    private fun submitClaim(claim: String) {
        if (state is CardState.Loaded) previous = shared to state        // not on a retry
        val api = connect()
        offline = api.offline
        run("Sending a claim", retry = { submitClaim(claim) }) {
            val r = api.createStory(claim, shared)
            CardState.Loaded(
                r.story, r.cards,
                thanks = when {
                    api.offline -> "Offline demo data: your line was not sent or saved."
                    r.created -> "Thank you. This is now a new story."
                    else -> "Thank you. Concorde already follows this story."
                },
                similar = r.similar,
            )
        }
    }

    private fun submitNote(story: Story, text: String, source: String) {
        val api = connect()
        offline = api.offline
        val before = (state as? CardState.Loaded)?.cards.orEmpty()
        previous = null
        run("Sending a note", retry = { submitNote(story, text, source) }) {
            api.writeNote(story.id, text, source)
            val review = before.firstOrNull { it.type == "under_review" } ?: Card("under_review", count = 0)
            CardState.Loaded(
                story, listOf(review.copy(count = (review.count ?: 0) + 1)) + before.filter { it.type == "factcheck" || it.type == "official" },
                thanks = if (api.offline) "Offline demo data: your note was not sent or saved."
                else "Thank you. Your note is now waiting for ratings.",
            )
        }
    }

    /** One request at a time: a new share replaces the one in progress. */
    private fun run(what: String, retry: () -> Unit, block: suspend () -> CardState) {
        job?.cancel()
        state = CardState.Loading
        job = lifecycleScope.launch {
            state = try {
                block()
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                Problems.saveError(this@CardActivity, what, e)
                CardState.Failed(e.message ?: "something went wrong", retry)
            }
        }
    }

    private val actions = object : CardActions {
        override fun checkText(text: String) = lookup(Links.parse(text))
        override fun pasteLink(): Boolean {
            val link = Links.firstUrl(clipboardText()) ?: return false
            lookup(Links.parse(link))
            return true
        }
        override fun otherLink() {
            job?.cancel()
            previous = (shared to state).takeIf { state is CardState.Loaded }
            shared = Links.Shared(null, null, null)
            state = CardState.NothingToCheck
        }
        override val back get() = previous?.let { (link, shown) ->
            {
                shared = link
                state = shown
                previous = null
            }
        }
        override fun sendClaim(claim: String) = submitClaim(claim)
        override fun writeNote(story: Story, text: String, source: String) = submitNote(story, text, source)
        override fun openGame() {
            startActivity(WebActivity.intent(this@CardActivity, WebActivity.GAME, "Check your facts").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            finish()
        }
        override fun openApp(tab: Int) {
            startActivity(
                Intent(this@CardActivity, MainActivity::class.java)
                    .putExtra(MainActivity.EXTRA_TAB, tab)
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            )
            finish()
        }
        override fun close() { closing = true }
        override val readScreen get() = if (postBehind) ({ askScreen.launch(ScreenReader.question(this@CardActivity)) }) else null
        override fun offlineData() {
            Prefs.setServerUrl(this@CardActivity, "")
            lookup(shared)
        }
    }

    @OptIn(ExperimentalMaterial3Api::class)
    @Composable
    private fun Sheet() {
        val sheetState = rememberModalBottomSheetState(skipPartiallyExpanded = true)
        LaunchedEffect(closing) {
            if (closing) {
                sheetState.hide()
                finish()
            }
        }
        ModalBottomSheet(
            onDismissRequest = { finish() },
            sheetState = sheetState,
            shape = RectangleShape,
            containerColor = Color.Transparent,                 // the glow and the glass are drawn below
            contentColor = Ink,
            tonalElevation = 0.dp,
            contentWindowInsets = { WindowInsets(0) },
            dragHandle = {
                // Light rising from the top edge of the card.
                Box(
                    Modifier.fillMaxWidth().height(32.dp).pointerInput(Unit) { detectTapGestures { closing = true } }.drawBehind {
                        val steps = 32
                        val h = size.height / steps
                        for (n in 0 until steps) {
                            val t = (n + 1f) / steps
                            drawRect(glow(0.6f * t * t), Offset(0f, n * h), Size(size.width, h))
                        }
                    },
                )
            },
            scrimColor = Color.Black.copy(alpha = 0.25f),       // the app behind must stay visible
        ) {
            ReadClipboard()
            // The card grows when the tally arrives. If that happens while it slides up, Compose leaves it too low.
            var height by remember { mutableIntStateOf(0) }
            LaunchedEffect(height) {
                delay(350)
                if (!closing) sheetState.expand()
            }
            val most = (LocalConfiguration.current.screenHeightDp * 0.84f).dp      // some of the post stays visible, and a tap on it closes the card
            Column(Modifier.weight(1f, fill = false).heightIn(max = most).onSizeChanged { height = it.height }.background(Glass)) {
                CardHeader(shared, offline, actions)
                Crossfade(state, Modifier.weight(1f, fill = false), label = "card") { s ->
                    Box(Modifier.verticalScroll(rememberScrollState())) { CardBody(s, offline, actions) }
                }
                Box(Modifier.navigationBarsPadding().imePadding()) { CardNav(actions) }
            }
        }
    }

    companion object {
        private const val CLIPBOARD_WAIT_MS = 1500L
        const val ACTION_FROM_BUBBLE = "app.concorde.FROM_BUBBLE"
        const val ACTION_CHECK = "app.concorde.CHECK"
    }
}
