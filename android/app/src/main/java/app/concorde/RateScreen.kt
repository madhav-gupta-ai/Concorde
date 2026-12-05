package app.concorde

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.launch

/**
 * The notes the server drew for this phone, one at a time. No Android classes, so it can be tested.
 * The answer (helpful or not) is only ever an argument: it is not stored, logged or put in a message.
 */
class RateModel(
    private val scope: CoroutineScope,
    private val api: () -> ConcordeApi,
    private val encoder: BallotEncoder = StubEncoder,
    private val onError: (Exception) -> Unit = {},
) {
    var notes by mutableStateOf<List<QueueItem>>(emptyList()); private set
    var busy by mutableStateOf(false); private set
    var loaded by mutableStateOf(false); private set
    var offline by mutableStateOf(false); private set
    var message by mutableStateOf<String?>(null); private set
    val warning get() = encoder.warning

    fun load() = work {
        message = null
        loaded = false
        val a = api()
        offline = a.offline
        notes = a.queue()
        loaded = true
    }

    fun rate(item: QueueItem, helpful: Boolean) = work {
        message = null
        val a = api()
        message = try {
            a.sendBallot(item.noteId, encoder.encode(side = null, helpful))     // no on-phone profile yet
            if (a.offline) "Offline demo data: nothing was sent." else "Thanks. Your rating was sent."
        } catch (e: ApiException) {
            if (e.code != 409) throw e
            "That note was already closed or rated. Here is the next one."
        }
        notes = notes - item
    }

    fun skip(item: QueueItem) {
        message = null
        notes = notes - item
    }

    private fun work(block: suspend () -> Unit) {
        if (busy) return
        busy = true
        scope.launch {
            try {
                block()
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                onError(e)
                message = "That did not work: ${e.message ?: "something went wrong"}."
            } finally {
                busy = false
            }
        }
    }
}

@Composable
fun RateScreen(model: RateModel) {
    LaunchedEffect(model) { model.load() }       // each time the tab opens: the queue may have changed

    Title("Rate a note", 32)
    Lead("Read the post and the proposed note, then say whether the note is helpful. Nobody asks or records your politics.")
    if (model.offline) Tag("Offline demo data")
    else model.warning?.let { TintBox { Small(it, Ink) } }
    model.message?.let { Small(it, Ink) }

    val item = model.notes.firstOrNull()
    if (item == null) {
        if (model.busy) Small("Loading…")
        else {
            if (model.loaded) Small("Nothing to rate right now. Come back later.")
            InkButton(if (model.loaded) "Look again" else "Try again", onClick = model::load)
        }
        return
    }
    AnimatedContent(item, transitionSpec = { fadeIn() togetherWith fadeOut() }, label = "note") { q ->
        Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
            // The post is drawn soft and rounded, as the platforms are; Concorde is the square panel under it.
            Column(Modifier.fillMaxWidth().background(Tint, RoundedCornerShape(16.dp)).padding(16.dp, 12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Kind("The post")
                Text(q.postText.ifBlank { q.storyTitle }, fontSize = 15.sp, lineHeight = 22.sp)
            }
            NotePanel("open", q.noteText, q.sources, label = "Proposed note")
            Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                InkButton("Helpful", Modifier.weight(1f), enabled = !model.busy) { model.rate(q, true) }
                InkButton("Not helpful", Modifier.weight(1f), enabled = !model.busy) { model.rate(q, false) }
            }
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Box(Modifier.weight(1f)) { Small(if (model.notes.size == 1) "Last one" else "${model.notes.size} to rate") }
                TextLink("Skip") { if (!model.busy) model.skip(q) }
            }
        }
    }
}
