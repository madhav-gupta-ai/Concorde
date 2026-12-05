package app.concorde

import android.Manifest
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Intent
import android.graphics.Color as AndroidColor
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.widget.ImageView
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.lifecycleScope
import kotlinx.coroutines.launch

class MainActivity : ComponentActivity() {

    private var tab by mutableIntStateOf(0)
    private var canOverlay by mutableStateOf(false)
    private var askedOverlay by mutableStateOf(false)
    private var bubbleOn by mutableStateOf(false)
    private var server by mutableStateOf("")
    private var serverSays by mutableStateOf<String?>(null)
    private var testing by mutableStateOf(false)
    private var member by mutableStateOf(false)
    private var lastError by mutableStateOf<String?>(null)
    private var lastShare by mutableStateOf<String?>(null)

    private val rateModel by lazy {
        RateModel(lifecycleScope, { ConcordeApi.from(this) }, onError = { Problems.saveError(this, "Rating", it) })
    }

    private var scope by mutableStateOf("france")
    private val stories by lazy { ListModel(lifecycleScope) { ConcordeApi.from(this).feed(scope) } }
    private val events by lazy { ListModel(lifecycleScope) { ConcordeApi.from(this).events() } }

    private val askNotifications = registerForActivityResult(ActivityResultContracts.RequestPermission()) { }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // The app is light only: dark icons in the system bars, also when the phone is in dark mode.
        val bars = SystemBarStyle.light(AndroidColor.TRANSPARENT, AndroidColor.TRANSPARENT)
        enableEdgeToEdge(bars, bars)
        tab = savedInstanceState?.getInt(EXTRA_TAB) ?: intent.getIntExtra(EXTRA_TAB, TAB_STORIES)
        setContent { ConcordeTheme { Tabs() } }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        tab = intent.getIntExtra(EXTRA_TAB, tab)
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        outState.putInt(EXTRA_TAB, tab)
    }

    override fun onResume() {
        super.onResume()
        val had = canOverlay
        canOverlay = Settings.canDrawOverlays(this)
        // Back from the system screen with the permission just given: the button comes on by itself.
        if (canOverlay && !had && askedOverlay) setBubble(true)
        bubbleOn = canOverlay && Prefs.bubbleWanted(this)
        if (bubbleOn) BubbleService.start(this)
        server = Prefs.serverUrl(this)
        member = Prefs.member(this)
        lastError = Problems.error(this)
        lastShare = Problems.share(this)
    }

    private fun setBubble(on: Boolean) {
        if (on) {
            if (Build.VERSION.SDK_INT >= 33) askNotifications.launch(Manifest.permission.POST_NOTIFICATIONS)
            BubbleService.start(this)
        } else {
            BubbleService.stop(this)
        }
        bubbleOn = on
    }

    private fun systemScreen(action: String) {
        startActivity(Intent(action, Uri.parse("package:$packageName")))
    }

    private fun openCard(text: String) {
        startActivity(
            Intent(this, CardActivity::class.java)
                .setAction(CardActivity.ACTION_CHECK)
                .putExtra(Intent.EXTRA_TEXT, text)
        )
    }

    /** Saves the address, then says what answers there. */
    private fun connect(typed: String) {
        val address = if (typed.isBlank()) "" else Links.serverAddress(typed)
        if (address == null) {
            serverSays = "This is not a valid address. Nothing was saved."
            return
        }
        Prefs.setServerUrl(this, address)
        server = address
        stories.clear()
        events.clear()
        member = Prefs.member(this)
        if (address.isEmpty()) {
            serverSays = "Using the offline demo data."
            return
        }
        testing = true
        serverSays = "Connecting…"
        lifecycleScope.launch {
            serverSays = try {
                HttpApi(address, Prefs.tokens(this@MainActivity)).health().describe()
            } catch (e: ApiException) {
                Problems.saveError(this@MainActivity, "Testing the server", e)
                "Saved, but ${e.message}. Is the server running? For a 192.168… address, the phone and the laptop must be on the same hotspot."
            } finally {
                testing = false
            }
        }
    }

    // ---------- screens ----------

    private val links: AppLinks = object : AppLinks {
        override fun check() { tab = TAB_CHECK }
        override fun rate() { tab = TAB_RATE }
        override fun page(path: String, title: String) = startActivity(WebActivity.intent(this@MainActivity, path, title))
        override fun game() = page(WebActivity.GAME, "Check your facts")
    }

    /** The website's frame: ink bar, logo, then the page. The sections are at the bottom, within reach of a thumb. */
    @Composable
    private fun Tabs() = Column(Modifier.fillMaxSize().background(Paper).safeDrawingPadding()) {
        BackHandler(enabled = tab != TAB_STORIES) { tab = TAB_STORIES }
        Row(Modifier.fillMaxWidth().background(glow(0.08f)).padding(start = 16.dp, end = 4.dp), verticalAlignment = Alignment.CenterVertically) {
            Image(painterResource(R.drawable.concorde_logo), "Concorde")
            Spacer(Modifier.weight(1f))
            HeaderIcon(Icons.GAME, "Check your facts, the game", links::game)
            HeaderIcon(Icons.BELL, "Notifications") { links.page("/notifications", "Notifications") }
        }
        Rule()
        CompositionLocalProvider(LocalApi provides remember(server) { ConcordeApi.from(this@MainActivity) }) {
            Box(Modifier.weight(1f)) {
                key(tab) {                            // each tab starts at its top
                    Column(
                        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(horizontal = 16.dp, vertical = 24.dp),
                        verticalArrangement = Arrangement.spacedBy(16.dp),
                    ) {
                        when (tab) {
                            TAB_STORIES -> {
                                FloatingLogo()
                                StoriesScreen(stories, scope, { scope = it; stories.clear(); stories.start() }, links)
                            }
                            TAB_RATE -> RateScreen(rateModel)
                            TAB_CHECK -> CheckTab()
                            TAB_EVENTS -> EventsScreen(events)
                            else -> MoreTab()
                        }
                    }
                }
            }
        }
        Rule()
        Row(Modifier.fillMaxWidth()) {
            listOf(Icons.STORIES to "Stories", Icons.RATE to "Rate", Icons.SEARCH to "Check", Icons.EVENTS to "Events", Icons.MORE to "More")
                .forEachIndexed { i, (icon, name) -> NavItem(icon, name, tab == i, Modifier.weight(1f)) { tab = i } }
        }
    }

    @Composable
    private fun HeaderIcon(icon: String, says: String, onClick: () -> Unit) = Box(
        Modifier.size(48.dp).clickable(role = Role.Button, onClickLabel = says, onClick = onClick).semantics { contentDescription = says },
        contentAlignment = Alignment.Center,
    ) { Icon(icon, 22.dp) }

    @Composable
    private fun CheckTab() {
        Title("Check a post", 32)
        Lead("Paste a link or the text of a post to see what citizens have said about it.")
        var text by rememberSaveable { mutableStateOf("") }
        InkField(text, { text = it }, "Link or text of a post")
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            InkButton("Check", primary = true, enabled = text.isNotBlank()) { openCard(text) }
            InkButton("See an example") { openCard(if (server.isBlank()) SAMPLE_LINK else SERVER_SAMPLE_LINK) }
        }
        Section("Without leaving the other app") {
            Small("In Instagram, Facebook, TikTok or X: Share → Concorde. Or copy the post's link and tap the floating logo.", Ink)
            Small("In the share menu, press and hold Concorde, then Pin. On many phones it then stays at the top.")
        }
        FloatingLogo()
    }

    /** The floating logo is what Concorde is for, so this is the first thing in the app until it is on, and stays there after. */
    @Composable
    private fun FloatingLogo() = Column(
        Modifier.fillMaxWidth().background(glow(0.2f), CardShape).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            AndroidView({ ImageView(it).apply { setImageResource(R.drawable.bubble) } }, Modifier.size(68.dp))
            Column(Modifier.weight(1f)) {
                Title(if (bubbleOn) "The floating logo is on" else "Concorde floats over your apps", 20)
            }
            if (canOverlay) Switch(checked = bubbleOn, onCheckedChange = ::setBubble)
        }
        if (bubbleOn) {
            Small("1. In Instagram, Facebook, TikTok or X: Share → Copy link.\n2. Tap the logo at the edge of the screen: it picks up the link.\n3. Read the note, vote, or add one. Tap outside to go on scrolling.", Ink)
            Small("Drag the logo to move it. Press and hold it to open this app.")
        } else {
            Small("The logo waits at the edge of your screen while you scroll. Copy a post's link, tap the logo, and see what citizens say about it.", Ink)
            InkButton("Turn on the floating logo", Modifier.fillMaxWidth(), primary = true) {
                if (canOverlay) setBubble(true) else {
                    askedOverlay = true
                    systemScreen(Settings.ACTION_MANAGE_OVERLAY_PERMISSION)
                }
            }
            if (!canOverlay) Small("Android opens a settings page: allow Concorde there, then come back.")
            if (!canOverlay && askedOverlay) {
                Small("Did Android say that access was denied? Open the app's settings, tap ⋮ at the top right, then “Allow restricted settings”. Then try again.", Ink)
                InkButton("Open the app's settings") { systemScreen(Settings.ACTION_APPLICATION_DETAILS_SETTINGS) }
            }
        }
    }

    @Composable
    private fun MoreTab() {
        Title("More", 32)
        GameCard(links::game)
        Column {
            listOf("/watchlist" to "Watchlist", "/circles" to "Circles", "/about" to "How it works", "/privacy" to "What an observer sees").forEach { (path, name) ->
                Rule()
                Row(Modifier.fillMaxWidth().heightIn(min = 52.dp).clickable(role = Role.Button) { links.page(path, name) }, verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.weight(1f)) { Title(name, 18) }
                    Text("Open", fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
                }
            }
        }
        Membership()
        Section("Server") {
            var typed by rememberSaveable(server) { mutableStateOf(server) }
            InkField(typed, { typed = it }, "https://…", keyboard = KeyboardType.Uri)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                InkButton("Save and test", enabled = !testing) { connect(typed) }
                if (server != Prefs.TEAM_SERVER) InkButton("Team server", enabled = !testing) { connect(Prefs.TEAM_SERVER) }
            }
            Small(serverSays ?: "Leave it empty to use the offline demo data.")
        }
        LastProblem()
    }

    @Composable
    private fun Membership() = Section("Membership") {
        if (member) {
            Text("This phone is a member.", fontSize = 15.sp)
            Small("No name, email or password is linked to it.")
            return@Section
        }
        var code by rememberSaveable { mutableStateOf("") }
        var says by rememberSaveable { mutableStateOf<String?>(null) }
        var busy by rememberSaveable { mutableStateOf(false) }
        Small("Anyone can read notes. When the server is invitation only, rating and writing need an invitation code. No name, email or password.")
        InkField(code, { code = it }, "Invitation code")
        InkButton("Become a member", enabled = code.isNotBlank() && server.isNotBlank() && !busy) {
            busy = true
            lifecycleScope.launch {
                says = try {
                    if (HttpApi(server, Prefs.tokens(this@MainActivity)).redeem(code.trim())) {
                        Prefs.setMember(this@MainActivity)
                        member = true
                        null
                    } else "This server does not use invitation codes yet."
                } catch (e: ApiException) {
                    if (e.code == 400) "This code is unknown or already used." else "That did not work: ${e.message}."
                } finally {
                    busy = false
                }
            }
        }
        if (server.isBlank()) Small("Connect to a server first.")
        says?.let { Small(it, Ink) }
    }

    /** For the team during testing: there is no logcat. Nothing here leaves the phone by itself. */
    @Composable
    private fun LastProblem() = Section("Last problem") {
        val report = listOfNotNull(
            lastError?.let { "ERROR\n$it" },
            lastShare?.let { "LAST SHARE\n$it" },
        ).joinToString("\n\n")
        if (report.isEmpty()) {
            Small("No error and no share yet.")
            return@Section
        }
        Small("Kept on this phone, never sent.")
        TintBox {
            Text(report, fontSize = 11.sp, fontFamily = FontFamily.Monospace, lineHeight = 15.sp, maxLines = 14, overflow = TextOverflow.Ellipsis)
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            InkButton("Copy") {
                getSystemService(ClipboardManager::class.java).setPrimaryClip(ClipData.newPlainText("Concorde problem", report))
            }
            InkButton("Clear") {
                Problems.clear(this@MainActivity)
                lastError = null
                lastShare = null
            }
        }
    }

    companion object {
        const val EXTRA_TAB = "tab"
        const val TAB_STORIES = 0
        const val TAB_RATE = 1
        const val TAB_CHECK = 2
        const val TAB_EVENTS = 3

        /** Listed in assets/fixtures/demo_links.json, so the offline mode has one noted post. */
        const val SAMPLE_LINK = "https://www.instagram.com/p/CONCORDE_SAMPLE/"

        /** A post of the server's invented dataset (backend/standin/posts.jsonl). */
        const val SERVER_SAMPLE_LINK = "https://facebook.example/post/p001"
    }
}
