package app.concorde

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.selection.selectable
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.launch

/** What the sheet is showing. */
sealed interface CardState {
    data object WaitingForClipboard : CardState
    data class ConfirmText(val text: String) : CardState
    data object NothingToCheck : CardState
    data object Loading : CardState
    data class Loaded(
        val story: Story?, val cards: List<Card>, val thanks: String? = null, val similar: List<Similar> = emptyList(),
        val screenText: String? = null,          // what was read on the screen, when the link had no note
        val screenFailed: Boolean = false,
    ) : CardState
    data class Failed(val message: String, val retry: () -> Unit) : CardState
}

/** What the sheet can do. The activity does the work, so the sheet can be drawn without one. */
interface CardActions {
    fun checkText(text: String)
    /** Checks the link that was copied last. False when there is none. */
    fun pasteLink(): Boolean
    fun otherLink()
    /** To what the card showed before. Null when there is nothing to go back to. */
    val back: (() -> Unit)?
    fun sendClaim(claim: String)
    fun writeNote(story: Story, text: String, source: String)
    fun openApp(tab: Int)
    fun openGame()
    /** Null when there is no post behind the card, for example when the link was pasted in the app. */
    val readScreen: (() -> Unit)?
    fun offlineData()
    fun close()
}

@Composable
fun CardHeader(shared: Links.Shared, offline: Boolean, actions: CardActions) = Column {
    Row(
        Modifier.fillMaxWidth().background(glow(0.14f)).padding(start = 16.dp, end = 4.dp).heightIn(min = 52.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Logo()
        Title("Concorde", 18)
        Spacer(Modifier.weight(1f))
        if (offline) Tag("Offline demo data")
        Box(Modifier.padding(horizontal = 12.dp)) { TextLink("Close") { actions.close() } }
    }
    Rule()
    shared.url?.let {
        Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Text(
                it.substringAfter("://").removePrefix("www."), Modifier.weight(1f), color = Muted, fontSize = 12.sp, maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            TextLink("Other link") { actions.otherLink() }
        }
        Rule()
    }
}

@Composable
fun CardBody(s: CardState, offline: Boolean, actions: CardActions) =
    Column(Modifier.fillMaxWidth().padding(16.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
        when (s) {
            CardState.WaitingForClipboard, CardState.Loading ->
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    CircularProgressIndicator(Modifier.size(20.dp), strokeWidth = 2.dp, color = Ink)
                    Small("Looking for community notes…")
                }
            CardState.NothingToCheck -> {
                actions.back?.let { TextLink("← Back", onClick = it) }
                Title("Which post?", 24)
                Small("In the app you are in, tap Share, then Copy link. Come back here and paste it.")
                var empty by remember { mutableStateOf(false) }
                InkButton("Paste the link", Modifier.fillMaxWidth(), primary = true) { empty = !actions.pasteLink() }
                if (empty) Small("No link was copied yet. Copy the post's link first.", ErrorRed)
                var link by rememberSaveable { mutableStateOf("") }
                InkField(link, { link = it }, "Or type a link or the post's text")
                if (link.isNotBlank()) InkButton("Check this post", primary = true) { actions.checkText(link) }
                actions.readScreen?.let { ReadScreen("No link? Read the post on my screen", it) }
            }
            is CardState.ConfirmText -> {
                Title("Check this text?")
                Small("What you copied has no link. Nothing has been sent.")
                TintBox { Text(s.text.take(400), fontFamily = Serif, fontSize = 15.sp, maxLines = 8, overflow = TextOverflow.Ellipsis) }
                InkButton("Check this text", primary = true) { actions.checkText(s.text) }
            }
            is CardState.Failed -> {
                Title("That did not work")
                Small(s.message.replaceFirstChar(Char::uppercase) + ".")
                InkButton("Try again", primary = true, onClick = s.retry)
                if (!offline) TextLink("Use the offline demo data instead") { actions.offlineData() }
            }
            is CardState.Loaded -> Loaded(s, offline, actions)
        }
    }

@Composable
private fun Loaded(s: CardState.Loaded, offline: Boolean, actions: CardActions) {
    s.thanks?.let { TintBox { Text(it, fontSize = 14.sp, lineHeight = 20.sp) } }
    val notes = s.cards.filter { it.type == "note" }
    if (notes.isEmpty()) NoNote(s, offline, actions)
    else s.story?.let { Title(it.title, 20) }
    notes.forEach { NotePanel("agreed", it.text.orEmpty(), it.sources, it.noteId, it.badge, it.meta) }
    References(s.cards)
}

/** No community note: say so first, then offer the next steps that help. */
@Composable
private fun NoNote(s: CardState.Loaded, offline: Boolean, actions: CardActions) {
    Title(if (s.screenText != null) "No community note on this post" else "No community note yet", 24)
    val review = s.cards.firstOrNull { it.type == "under_review" }
    val story = s.story
    when {
        story == null -> {
            s.screenText?.let {
                TintBox {
                    Kind("Read on your screen")
                    Text("“$it”", fontSize = 14.sp, lineHeight = 20.sp, maxLines = 4, overflow = TextOverflow.Ellipsis)
                }
                Small((if (offline) "Nothing was sent." else "Only text was sent.") + " The picture stayed on your phone and is gone.")
            }
            if (s.screenFailed) Small("No post text could be read on the screen.", Ink)
            if (s.screenText != null && s.similar.isEmpty()) Small("Nothing close to it has a note either.", Ink)
            SimilarNotes(s.similar)
            if (s.screenText == null) actions.readScreen?.let { ReadScreen("Read the post on my screen", it) }
            AskClaim(actions, s.screenText.orEmpty())
        }
        review != null -> {
            val n = review.count ?: 0
            Small("${if (n == 1) "One note is" else "$n notes are"} waiting for ratings on “${story.title}”.", Ink)
            if (review.ratings != null && review.needed != null) Progress(review.ratings, review.needed)
            ProposedNotes(story)
            WriteNote(offline, startOpen = false, back = null) { text, source -> actions.writeNote(story, text, source) }
            SimilarNotes(s.similar)
        }
        else -> {
            Small("Story: ${story.title}", Ink)
            Small(
                if (story.status == "no_agreement") "People did not agree on an earlier note. You can write another one."
                else "Do you know where this comes from? Add the first note."
            )
            // The closest notes come first when there are any; the form then opens on request.
            SimilarNotes(s.similar)
            WriteNote(offline, startOpen = s.similar.isEmpty() || actions.back != null, back = actions.back) { text, source -> actions.writeNote(story, text, source) }
        }
    }
}

@Composable
private fun ReadScreen(name: String, read: () -> Unit) = Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
    InkButton(name, Modifier.fillMaxWidth(), onClick = read)
    Small("Android asks you first. Your phone reads the text itself and sends only that, to look for the closest notes.")
}

/** The notes that are not decided yet, to vote on without leaving the card. Shown only when asked for. */
@Composable
private fun ProposedNotes(story: Story) {
    val api = LocalApi.current
    val scope = rememberCoroutineScope()
    var notes by remember(story.id) { mutableStateOf<List<StoryNote>?>(null) }
    var busy by remember { mutableStateOf(false) }
    var problem by remember { mutableStateOf<String?>(null) }
    val open = notes
    if (open == null) InkButton(if (busy) "Loading…" else "Read and vote", primary = true, enabled = api != null && !busy) {
        busy = true
        scope.launch {
            try {
                notes = api!!.notes(story.id).filter { it.status == "open" }
                problem = null
            } catch (e: ApiException) {
                problem = "That did not work: ${e.message}."
            } finally {
                busy = false
            }
        }
    } else {
        open.forEach { NotePanel(it.status, it.text, it.sources) { VoteRow(it.noteId, it.rated) } }
        if (open.isEmpty()) Small("These notes were just decided. Check the post again.")
        else StubEncoder.warning?.let { Small(it) }
    }
    problem?.let { Small(it, ErrorRed) }
}

private val MATCH = mapOf("copy-pasta" to "Same text", "rewording" to "Same message, reworded", "translation" to "Same message, translated")

/**
 * The community notes of the closest stories. A post that says the same thing shows its note at once. One that is
 * only close may be about something else, so its note opens when the reader says it is the same thing.
 */
@Composable
fun SimilarNotes(similar: List<Similar>) {
    if (similar.isEmpty()) return
    Section(if (similar.size == 1) "Most similar post with a note" else "The ${similar.size} most similar posts with a note") {
        similar.forEach { s ->
            var open by rememberSaveable(s.story.id) { mutableStateOf(s.match != null) }
            Kind("${MATCH[s.match] ?: "May be about something else"} · ${Math.round(100 * s.score).coerceAtMost(100)}% similar")
            Title(s.story.title, 17)
            if (open) s.cards.forEach { NotePanel("agreed", it.text.orEmpty(), it.sources, it.noteId, it.badge, it.meta) }
            else InkButton("Same thing? Show the note") { open = true }
        }
    }
}

/** The extension's scale: a thin track with a bar on it. Grey, because it counts ratings and is not a score. */
@Composable
private fun Progress(ratings: Int, needed: Int) = Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
    Box(Modifier.fillMaxWidth().height(6.dp), contentAlignment = Alignment.CenterStart) {
        Box(Modifier.fillMaxWidth().height(2.dp).background(RuleGrey))
        val share = (ratings.toFloat() / needed.coerceAtLeast(1)).coerceIn(0f, 1f)
        if (share > 0) Box(Modifier.fillMaxWidth(share.coerceAtLeast(0.01f)).height(6.dp).background(Low))
    }
    Small("%,d of %,d ratings".format(java.util.Locale.ENGLISH, ratings, needed))
}

@Composable
private fun AskClaim(actions: CardActions, start: String) {
    var claim by rememberSaveable { mutableStateOf(start.take(280)) }
    Title("Add one", 18)
    Small("First, what does the post claim? One line is enough.")
    InkField(claim, { claim = it.take(280) }, "e.g. Polling stations close at 6 pm")
    InkButton("Next: write the note", primary = true, enabled = claim.isNotBlank()) { actions.sendClaim(claim.trim()) }
}

@Composable
fun WriteNote(offline: Boolean, startOpen: Boolean, back: (() -> Unit)? = null, post: (text: String, source: String) -> Unit) {
    var open by rememberSaveable { mutableStateOf(startOpen) }
    if (!open) {
        InkButton("Add a note") { open = true }
        return
    }
    var text by rememberSaveable { mutableStateOf("") }
    var source by rememberSaveable { mutableStateOf("") }
    val link = Links.source(source)
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        InkField(text, { text = it.take(Links.NOTE_MAX) }, "Write a note. Facts about the post, not the person.", lines = 3)
        InkField(source, { source = it }, "Link to your source", keyboard = KeyboardType.Uri)
        val missing = when {
            text.isBlank() -> null
            text.trim().length < Links.NOTE_MIN -> "A few more words: at least ${Links.NOTE_MIN} characters."
            link == null -> "Add a link to your source."
            else -> null
        }
        missing?.let { Small(it) }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            InkButton("Post note", primary = true, enabled = text.trim().length >= Links.NOTE_MIN && link != null) {
                post(text.trim(), link!!)
            }
            InkButton("Back") { if (back != null) back() else open = false }
        }
        if (offline) Small("Offline demo data: your note will not be sent.")
    }
}

/** Fact-checks and official information that came with a story. */
@Composable
fun References(cards: List<Card>) = cards.forEach { c ->
    val (kind, detail) = when (c.type) {
        "factcheck" -> "Fact-check by ${c.publisher.orEmpty()}" to c.verdict
        "official" -> "Official information · ${c.service.orEmpty()}" to null
        else -> return@forEach
    }
    val context = LocalContext.current
    Column(
        Modifier.fillMaxWidth().background(Paper, CardShape).clickable(enabled = c.url != null, role = Role.Button) { context.openWeb(c.url.orEmpty()) }.padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        Kind(listOfNotNull(kind, detail).joinToString(" · "))
        Text(
            c.headline.orEmpty(), fontFamily = Serif, fontWeight = FontWeight.Bold, fontSize = 16.sp, lineHeight = 22.sp,
            textDecoration = if (c.url != null) TextDecoration.Underline else null,
        )
    }
}

/** From the card into the app, whatever the card is showing. */
@Composable
fun CardNav(actions: CardActions) = Column {
    Rule()
    Row(Modifier.fillMaxWidth()) {
        NavItem(Icons.STORIES, "Open app", false, Modifier.weight(1f)) { actions.openApp(MainActivity.TAB_STORIES) }
        NavItem(Icons.RATE, "Rate", false, Modifier.weight(1f)) { actions.openApp(MainActivity.TAB_RATE) }
        NavItem(Icons.EVENTS, "Events", false, Modifier.weight(1f)) { actions.openApp(MainActivity.TAB_EVENTS) }
        NavItem(Icons.GAME, "Game", false, Modifier.weight(1f)) { actions.openGame() }
    }
}

@Composable
fun NavItem(icon: String, name: String, on: Boolean, modifier: Modifier = Modifier, onClick: () -> Unit) = Column(
    modifier.padding(horizontal = 4.dp, vertical = 5.dp).background(if (on) Tint else Color.Transparent, CardShape).selectable(on, role = Role.Tab, onClick = onClick).padding(vertical = 6.dp),
    horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.spacedBy(3.dp),
) {
    Icon(icon, 20.dp, Ink)
    Text(name, fontSize = 11.sp, fontWeight = FontWeight.SemiBold, color = if (on) Ink else Muted, maxLines = 1)
}
