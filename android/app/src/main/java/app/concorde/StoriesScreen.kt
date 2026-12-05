package app.concorde

import androidx.compose.foundation.background
import androidx.compose.ui.graphics.Color
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import java.util.Locale

/** A list from the server that a tab shows: kept while the app is open, loaded again on request. */
class ListModel<T>(private val scope: CoroutineScope, private val load: suspend () -> List<T>) {
    var items by mutableStateOf<List<T>?>(null); private set
    var error by mutableStateOf<String?>(null); private set
    private var job: Job? = null

    fun clear() {
        job?.cancel()
        items = null
        error = null
    }

    fun start() { if (items == null) reload() }

    fun reload() {
        job?.cancel()
        error = null
        job = scope.launch {
            try {
                items = load()
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                error = e.message ?: "something went wrong"
            }
        }
    }
}

/** Loading, a problem with a way out, or the list. */
@Composable
fun <T> Loadable(model: ListModel<T>, show: @Composable (List<T>) -> Unit) {
    LaunchedEffect(model) { model.start() }
    model.error?.let {
        Small("This could not be loaded: $it.", ErrorRed)
        InkButton("Try again", onClick = model::reload)
    }
    val items = model.items
    if (items != null) show(items) else if (model.error == null) Small("Loading…")
}

val SCOPES = listOf("france" to "France", "world" to "Worldwide", "all" to "All")

/** What the Stories tab can open. */
interface AppLinks {
    fun check()
    fun rate()
    fun page(path: String, title: String)
    fun game()
}

@Composable
fun StoriesScreen(model: ListModel<FeedItem>, scope: String, onScope: (String) -> Unit, links: AppLinks) {
    val api = LocalApi.current
    Title("People who disagree, agreeing on facts.", 36)
    Lead("Share a post to Concorde and see what citizens agreed about it.", 18)
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        InkButton("Check a post", primary = true, onClick = links::check)
        InkButton("Rate a note", onClick = links::rate)
    }
    GameCard(links::game)
    PartTitle("Stories citizens are checking", "Each story groups the posts that carry one claim.")
    if (api?.offline == true) Tag("Offline demo data") else StubEncoder.warning?.let { Small(it) }
    Row(Modifier.background(Tint, Pill).padding(3.dp)) {
        SCOPES.forEach { (k, name) ->
            val on = k == scope
            Box(
                Modifier.background(if (on) Ink else Color.Transparent, Pill).heightIn(min = 40.dp)
                    .clickable(role = Role.Tab) { onScope(k) }.padding(horizontal = 14.dp),
                contentAlignment = Alignment.Center,
            ) { Text(name, fontSize = 14.sp, fontWeight = FontWeight.SemiBold, color = if (on) Color.White else Ink) }
        }
    }
    Loadable(model) { items ->
        if (items.isEmpty()) Small("No story here right now.")
        items.forEach { key(it.story.id) { StoryCard(it, links) } }
        Small("About seven stories in ten are the most reported; the rest are drawn at random, so less visible stories get rated too.")
        InkButton("Show other stories", onClick = model::reload)
    }
}

@Composable
fun GameCard(open: () -> Unit) = Row(
    Modifier.fillMaxWidth().background(glow(0.16f), CardShape).clickable(role = Role.Button, onClick = open).padding(14.dp),
    verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(14.dp),
) {
    Icon(Icons.GAME, 32.dp)
    Column(Modifier.weight(1f)) {
        Title("Check your facts", 19)
        Small("The Concorde game")
    }
    Text("Play", fontSize = 14.sp, fontWeight = FontWeight.SemiBold)
}

private val STATUS = mapOf(
    "noted" to "Citizens added context", "under_review" to "Notes under review",
    "no_note" to "No context yet", "no_agreement" to "No agreement",
)

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun StoryCard(it: FeedItem, links: AppLinks) = Column(Modifier.fillMaxWidth().card().padding(14.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
    val story = it.story
    Box(Modifier.clickable(role = Role.Button) { links.page("/story?id=${story.id}", "Story") }) { Title(story.title, 19) }
    Lead(story.claim, 16)
    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Chip(STATUS[story.status] ?: story.status, filled = story.status == "noted")
        it.extra.category?.let { c -> Chip(c) }
        if (story.signals.impersonation) Chip("imitates a real site", strong = true)
        if (story.signals.copyPaste) Chip("copy-paste", strong = true)
        if (story.signals.voting) Chip("voting procedure", strong = true)
    }
    Small(
        listOfNotNull(
            "%,d reports".format(Locale.ENGLISH, story.reports), it.extra.region, if (it.pick == "trending") "Trending" else "Random pick",
        ).joinToString(" · ")
    )
    it.notes.forEach { n ->
        val card = it.cards.firstOrNull { c -> c.noteId == n.noteId }
        NotePanel(n.status, n.text, n.sources, n.noteId, card?.badge, card?.meta, nested = true) {
            if (n.status == "open") VoteRow(n.noteId, n.rated)
        }
    }
    References(it.cards)
    if (it.notes.isEmpty()) FirstNote(story)
}

/** Writing the first note of a story, from the Stories tab. */
@Composable
private fun FirstNote(story: Story) {
    val api = LocalApi.current ?: return
    val scope = rememberCoroutineScope()
    var says by remember { mutableStateOf<String?>(null) }
    var sent by remember { mutableStateOf(false) }
    Small("No community note yet.")
    if (!sent) WriteNote(api.offline, startOpen = false) { text, source ->
        scope.launch {
            says = try {
                api.writeNote(story.id, text, source)
                sent = true
                if (api.offline) "Offline demo data: your note was not sent or saved." else "Thank you. Your note is now waiting for ratings."
            } catch (e: ApiException) {
                "That did not work: ${e.message}."
            }
        }
    }
    says?.let { Small(it, Ink) }
}
