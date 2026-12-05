package app.concorde

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch

/** The server behind the screen. Null only when a screen is drawn without one. */
val LocalApi = staticCompositionLocalOf<ConcordeApi?> { null }

fun noteLabel(status: String) = when (status) {
    "agreed" -> "Citizens added context"
    "no_agreement" -> "Proposed note, no agreement"
    else -> "Proposed note, not yet agreed"
}

/**
 * One note, drawn as on the site. An agreed note carries the heavy ink rule; a proposed one is framed quietly.
 * A decided note also shows how each side rated it.
 */
@Composable
fun NotePanel(
    status: String, text: String, sources: List<Source>, noteId: String? = null, badge: String? = null, meta: String? = null,
    label: String = noteLabel(status), nested: Boolean = false, extra: @Composable ColumnScope.() -> Unit = {},
) {
    val context = LocalContext.current
    val agreed = status == "agreed"
    Column(if (nested) Modifier.fillMaxWidth().background(Paper, CardShape) else Modifier.fillMaxWidth().card()) {
        Column(Modifier.padding(horizontal = 14.dp).padding(bottom = 14.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Row(Modifier.padding(top = 12.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Logo(26.dp)
                Title(label, 17)
            }
            if (badge == "cross_side") Row { Chip("Helpful to both sides", filled = true) }
            Text(text, fontFamily = Serif, fontSize = 16.sp, lineHeight = 24.sp)
            if (noteId != null && status != "open") AgreementBars(noteId, meta)
            if (badge == "cross_side") Title("People who usually disagree both found this helpful.", 16)
            Sources(sources) { context.openWeb(it) }
            if (noteId == null || status == "open") meta?.let { Small(it.replaceFirstChar(Char::uppercase)) }
            extra()
        }
    }
}

/** The share of each side that found the note helpful. A note posted by the team has no tally, so nothing is drawn. */
@Composable
private fun AgreementBars(noteId: String, otherwise: String?) {
    val api = LocalApi.current ?: return
    var a by remember(noteId) { mutableStateOf<Agreement?>(null) }
    LaunchedEffect(noteId, api) {
        a = try { api.agreement(noteId) } catch (e: CancellationException) { throw e } catch (e: Exception) { null }
    }
    val known = a
    if (known != null) AgreementBars(known) else otherwise?.let { Small(it.replaceFirstChar(Char::uppercase)) }
}

@Composable
fun AgreementBars(a: Agreement) = Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
    val grow = remember { Animatable(0f) }
    LaunchedEffect(Unit) { grow.animateTo(1f, tween(600)) }
    Rule()
    if (a.people > 0) {
        Title("%,d of %,d people found this helpful".format(java.util.Locale.ENGLISH, a.helpful, a.people), 17)
        if (a.simulated) Small("Demo data: these ratings are simulated.")
    }
    a.bars.forEach { (side, percent) ->
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Text(side, fontSize = 13.sp, fontWeight = FontWeight.SemiBold, color = Muted)
            BoxWithConstraints(Modifier.weight(1f).height(14.dp), contentAlignment = Alignment.CenterStart) {
                Box(Modifier.fillMaxWidth().height(6.dp).background(Tint, Pill))
                val colour = if (a.mark == null) Ink else if (percent >= a.mark) Red else Low
                Box(Modifier.width(maxWidth * percent / 100 * grow.value).height(6.dp).background(colour, Pill))
                a.mark?.let { Box(Modifier.offset(x = maxWidth * it / 100).width(1.dp).height(14.dp).background(Ink)) }
            }
            Text("$percent%", Modifier.width(52.dp), fontFamily = Serif, fontWeight = FontWeight.Bold, fontSize = 20.sp, textAlign = TextAlign.End)
        }
    }
    Small(
        if (a.sided) "Share of each side that found the note helpful." + (a.mark?.let { " The mark is the $it% each side must reach." } ?: "")
        else "Share of raters who found the note helpful. Leanings were not measured."
    )
}

/**
 * "Was this helpful?" The two buttons look the same on purpose: neither answer is suggested.
 * The answer stays in this composable only, to show which button was pressed.
 */
@Composable
fun VoteRow(noteId: String, alreadyRated: Boolean = false) {
    val api = LocalApi.current
    val scope = rememberCoroutineScope()
    var pressed by remember(noteId) { mutableStateOf<Boolean?>(null) }
    var says by remember(noteId) { mutableStateOf(if (alreadyRated) "You rated this note." else null) }
    if (!alreadyRated) {
        Small("Was this helpful?")
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            listOf(true to "Helpful", false to "Not helpful").forEach { (helpful, name) ->
                InkButton(name, Modifier.weight(1f), primary = pressed == helpful, enabled = pressed == null || pressed == helpful) {
                    if (pressed != null || api == null) return@InkButton
                    pressed = helpful
                    scope.launch {
                        says = try {
                            api.sendBallot(noteId, StubEncoder.encode(side = null, helpful), requested = false)
                            if (api.offline) "Offline demo data: nothing was sent." else "Thank you. Your rating was counted."
                        } catch (e: ApiException) {
                            if (e.code == 409) "This note was already closed or rated."
                            else { pressed = null; "That did not work: ${e.message}." }
                        }
                    }
                }
            }
        }
    }
    says?.let { Small(it, Ink) }
}
