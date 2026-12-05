package app.concorde

/**
 * Finds the post's own words among everything that was read on the screen. No Android classes, so it can be tested.
 * A screen also holds names, buttons, counters and the clock; a post is the large text with several words.
 */
object ScreenText {
    data class Line(val text: String, val left: Int, val top: Int, val right: Int, val bottom: Int) {
        val height get() = bottom - top
    }

    private const val MIN_WORDS = 4
    private const val MIN_LETTERS = 20
    const val MAX = 400

    /** The texts worth looking up, best first. At most two: usually the picture's text and the caption. */
    fun pick(lines: List<Line>, screenHeight: Int): List<String> {
        val body = lines.filter { it.top > screenHeight * 0.04 && it.bottom < screenHeight * 0.95 && it.height > 0 }.sortedBy { it.top }
        val groups = mutableListOf<MutableList<Line>>()
        for (line in body) {
            val home = groups.lastOrNull { g ->
                val last = g.last()
                val ratio = line.height.toFloat() / last.height
                line.top - last.bottom < maxOf(line.height, last.height) && ratio in 0.6f..1.65f &&
                    minOf(line.right, last.right) > maxOf(line.left, last.left)
            }
            if (home != null) home += line else groups += mutableListOf(line)
        }
        return groups
            .map { g -> tidy(g.joinToString(" ") { it.text }) to g.map { it.height }.average() }
            .filter { (t, _) -> t.split(' ').count { w -> w.any(Char::isLetterOrDigit) } >= MIN_WORDS && t.count(Char::isLetter) >= MIN_LETTERS }
            .sortedByDescending { (t, height) -> minOf(t.length, 200) * height }
            .map { it.first }.distinctBy { it.lowercase() }.take(2)
    }

    /** One line, and no shouting: the server's matcher reads "ELECTORAL BOARD" less well than "electoral board". */
    private fun tidy(text: String): String {
        val one = text.replace(Regex("\\s+"), " ").trim().take(MAX)
        val letters = one.filter(Char::isLetter)
        if (letters.isEmpty() || letters.count(Char::isUpperCase) < letters.length * 0.7) return one
        return Regex("(^|[.!?:] )(\\p{L})").replace(one.lowercase()) { it.groupValues[1] + it.groupValues[2].uppercase() }
    }
}
