package app.concorde

import kotlinx.serialization.decodeFromString
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class FixturesTest {
    private val dir = File("src/main/assets/fixtures")       // unit tests run in the app module's folder

    @Test
    fun everyFixtureDecodes() {
        val files = dir.listFiles()!!.sortedBy { it.name }
        assertTrue(files.isNotEmpty())
        for (f in files) {
            val text = f.readText()
            when {
                f.name == "demo_links.json" -> json.decodeFromString<Map<String, String>>(text).values.forEach {
                    assertTrue("$it is missing", File(dir, it).exists())
                }
                f.name.startsWith("resolve_") -> assertTrue(json.decodeFromString<ResolveResponse>(text).cards.isNotEmpty())
                f.name.startsWith("stories_") -> {
                    val r = json.decodeFromString<StoryResponse>(text)
                    assertNotNull(r.story)
                    assertEquals(listOf("none"), r.cards.map { it.type })
                }
                f.name == "queue.json" -> assertTrue(json.decodeFromString<QueueResponse>(text).notes.isNotEmpty())
                f.name == "feed.json" -> {
                    val notes = json.decodeFromString<List<FeedItem>>(text).flatMap { it.notes }
                    assertTrue(notes.any { it.status == "open" } && notes.any { Agreement.of(it.released, NoteRule())?.sided == true })
                }
                f.name == "events.json" -> {
                    val events = json.decodeFromString<List<Event>>(text)
                    val first = events.minBy { it.start() }
                    assertEquals(events.size, coming(events, first.start()).size)
                    assertTrue(first !in coming(events, first.end().plusMinutes(1)))
                }
                else -> throw AssertionError("No test for ${f.name}")
            }
        }
    }

    /** The server's own example answers (docs/CONTRACT.md, section 4). If these change, the app must follow. */
    @Test
    fun serverFixturesDecode() {
        fun read(name: String) = File("../../backend/fixtures/$name").readText()
        val noted = json.decodeFromString<ResolveResponse>(read("resolve_note.json"))
        assertEquals(listOf("note", "factcheck", "official"), noted.cards.map { it.type })
        assertTrue(noted.cards[0].run { !noteId.isNullOrBlank() && !text.isNullOrBlank() && sources.all { Links.isWeb(it.url) } })
        assertTrue(noted.cards.drop(1).all { !it.headline.isNullOrBlank() && Links.isWeb(it.url!!) })
        val review = json.decodeFromString<ResolveResponse>(read("resolve_under_review.json"))
        assertNotNull(review.cards.first { it.type == "under_review" }.count)
        val none = json.decodeFromString<ResolveResponse>(read("resolve_none.json"))
        assertNull(none.story)
        assertEquals("none", none.cards.single().type)
        assertTrue(json.decodeFromString<StoryResponse>(read("stories_create.json")).story.id.isNotBlank())
        val queue = json.decodeFromString<QueueResponse>(read("queue.json")).notes
        assertTrue(queue.isNotEmpty() && queue.all { it.noteId.isNotBlank() && it.noteText.isNotBlank() && it.postText.isNotBlank() })
    }

    @Test
    fun unknownCardTypesAndFieldsAreHarmless() {
        val r = json.decodeFromString<ResolveResponse>(
            """{"story": null, "later": {"a": 1}, "cards": [{"type": "video", "seconds": 3}, {"type": "note", "sources": null}]}""",
        )
        assertEquals(listOf("video", "note"), r.cards.map { it.type })
        assertTrue(r.cards[1].sources.isEmpty())
        assertNull(r.story)
    }
}
