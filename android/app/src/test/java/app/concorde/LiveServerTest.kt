package app.concorde

import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test

/**
 * The app's real HTTP code against a running server with fresh placeholder content. Skipped unless
 * CONCORDE_LIVE holds its address. It writes to that server's database: use a throwaway one (see android/README.md).
 */
class LiveServerTest {
    private val address = System.getenv("CONCORDE_LIVE").orEmpty()

    private fun phone() = HttpApi(address, object : TokenStore {
        var t: String? = null
        override fun get() = t
        override fun set(token: String) { t = token }
        override fun clear() { t = null }
    })

    @Test
    fun theDemoFlow() = runBlocking {
        assumeTrue(address.isNotEmpty())
        val phone = phone()
        println(phone.health().describe())

        // A known post, then one nobody has seen, then a claim, then the same post again.
        val known = phone.resolve(Links.parse("look https://facebook.example/post/p001?igsh=abc"))
        assertEquals("s01", known.story!!.id)
        val fresh = Links.parse("https://www.instagram.com/p/LIVE${System.nanoTime()}/?igsh=abc")
        assertEquals("none", phone.resolve(fresh).cards.single().type)
        val made = phone.createStory("Zorblax ${System.nanoTime()} quuxified plimsoll", fresh)
        assertTrue(made.created)
        assertEquals("none", made.cards.single().type)
        val again = phone.resolve(fresh)
        assertEquals(made.story.id, again.story!!.id)
        assertEquals("link", again.match.method)
        assertEquals("one person counts once", made.story.reports, again.story!!.reports)
        assertEquals(made.story.reports + 1, phone().resolve(fresh).story!!.reports)

        // Someone writes the first note.
        phone.writeNote(made.story.id, "The quuxified plimsoll was already seen in 2019.", "https://example.org/source")
        val review = phone.resolve(fresh).cards.single()
        assertEquals("under_review", review.type)
        assertEquals(1, review.count)
        assertEquals(0, review.ratings)

        // Enough phones rate that note "helpful" from the card: it closes, and the post shows it with its tally.
        val note = phone.notes(made.story.id).single()
        assertEquals("open", note.status)
        var refused = false
        repeat(60) {
            if (!refused) try {
                phone().sendBallot(note.noteId, StubEncoder.encode(null, true), requested = false)
            } catch (e: ApiException) {
                assertEquals(409, e.code)
                refused = true
            }
        }
        assertTrue("the note never closed", refused)
        val after = phone.resolve(fresh)
        assertEquals("noted", after.story!!.status)
        assertEquals("note", after.cards.first().type)
        assertEquals(listOf("All raters" to 100), phone.agreement(note.noteId)!!.bars)

        // What the other tabs read.
        assertTrue(phone.feed("france").any { it.notes.isNotEmpty() })
        assertTrue(phone.queue().isNotEmpty())
        assertTrue(phone.events().all { it.end() > it.start() })
    }
}
