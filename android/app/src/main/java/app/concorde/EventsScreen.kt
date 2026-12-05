package app.concorde

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.width
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import java.time.OffsetDateTime
import java.time.ZoneId
import java.time.ZonedDateTime
import java.time.format.DateTimeFormatter
import java.util.Locale

private val PARIS = ZoneId.of("Europe/Paris")
private fun format(pattern: String) = DateTimeFormatter.ofPattern(pattern, Locale.ENGLISH)
private val TALKS = setOf("talk", "masterclass", "panel", "conference")

fun Event.start(): ZonedDateTime = OffsetDateTime.parse(starts).atZoneSameInstant(PARIS)
fun Event.end(): ZonedDateTime = OffsetDateTime.parse(ends).atZoneSameInstant(PARIS)

/** Not over yet, soonest first. */
fun coming(events: List<Event>, now: ZonedDateTime): List<Event> = events.filter { it.end() >= now }.sortedBy { it.start() }

@Composable
fun EventsScreen(model: ListModel<Event>) {
    Title("Talks and evenings", 32)
    Lead("Expert talks on disinformation and democratic sovereignty, and the monthly evenings where circles rate and write together.")
    Small("Demonstration programme: every event except the hackathon is invented, and no speaker has been asked.")
    Loadable(model) { all ->
        val now = ZonedDateTime.now(PARIS)
        val (talks, evenings) = coming(all, now).partition { it.kind in TALKS }
        if (talks.isEmpty() && evenings.isEmpty()) Small("No event is scheduled right now.")
        if (talks.isNotEmpty()) {
            PartTitle("Coming up")
            talks.forEach { key(it.id) { EventCard(it, now) } }
        }
        if (evenings.isNotEmpty()) {
            PartTitle("Evenings and workshops")
            evenings.forEach { key(it.id) { EventCard(it, now) } }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun EventCard(e: Event, now: ZonedDateTime) = Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
    val start = e.start()
    val end = e.end()
    val sameDay = start.toLocalDate() == end.toLocalDate()
    Rule()
    Row(verticalAlignment = Alignment.Bottom, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Title(start.format(format("d")), 28)
        Box(Modifier.alignByBaseline()) { Kind(start.format(format("MMM yyyy"))) }
        Box(Modifier.alignByBaseline()) { Small(start.format(format("EEE HH:mm")) + if (sameDay) "" else " to " + end.format(format("d MMM"))) }
    }
    Title(e.title, 20)
    e.speaker?.let { Text(it, fontSize = 14.sp, fontWeight = FontWeight.SemiBold) }
    Small(listOfNotNull(e.place, e.city.takeIf { it !in e.place }, e.circle).joinToString(" · "))
    Lead(e.description, 16)
    FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        if (now in start..end) Chip("happening now", filled = true)
        Chip(if (e.kind == "soiree") "soirée" else e.kind, strong = true)
        if (e.openTo == "members") Chip("members")
    }
    if (e.agenda.isNotEmpty()) {
        var open by remember { mutableStateOf(false) }
        TextLink(if (open) "Hide agenda" else "Agenda") { open = !open }
        if (open) e.agenda.forEachIndexed { i, line -> Text("${i + 1}. $line", fontFamily = Serif, fontSize = 15.sp, lineHeight = 22.sp) }
    }
    if (e.seats > 0) Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(10.dp)) {
        Box(Modifier.width(160.dp).height(2.dp).background(RuleGrey)) {
            Box(Modifier.fillMaxWidth((e.going.toFloat() / e.seats).coerceIn(0f, 1f)).height(2.dp).background(Low))
        }
        Small(if (e.going >= e.seats) "Full · ${e.seats} seats" else "${e.going} going · ${e.seats} seats")
    }
}
