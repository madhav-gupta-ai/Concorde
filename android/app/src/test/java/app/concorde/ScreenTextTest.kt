package app.concorde

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class ScreenTextTest {
    private fun line(text: String, top: Int, height: Int, left: Int = 60) = ScreenText.Line(text, left, top, left + text.length * height / 2, top + height)

    @Test
    fun thePostIsFoundAmongTheButtons() {
        val screen = listOf(
            line("14:32", 20, 30), line("concorde_user", 180, 34, 150), line("Follow", 180, 34, 800),
            line("OUR TRANSPORT PLAN", 600, 80), line("MADE EVERY REGIONAL", 700, 80), line("TRAIN FREE FOR", 800, 80),
            line("UNDER-26S. RIDERSHIP", 900, 80), line("IS UP 60%.", 1000, 80), line("CIVIC HORIZON", 1230, 34, 700),
            line("Liked by someone and 12 others", 1500, 34), line("Add a comment for your friends here", 2300, 34),
        )
        val found = ScreenText.pick(screen, 2340)
        assertEquals("Our transport plan made every regional train free for under-26s. Ridership is up 60%.", found.first())
        assertTrue(found.size <= 2 && found.none { "14:32" in it || "Add a comment" in it })
    }

    @Test
    fun aScreenWithoutAPostGivesNothing() {
        assertEquals(emptyList<String>(), ScreenText.pick(listOf(line("Home", 500, 40), line("12 likes", 800, 40)), 2340))
        assertEquals(emptyList<String>(), ScreenText.pick(emptyList(), 2340))
    }
}
