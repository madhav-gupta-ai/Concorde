package app.concorde

import okhttp3.HttpUrl.Companion.toHttpUrlOrNull

/**
 * Pulls the post's link out of what a share or the clipboard hands us, and strips the sharer's
 * own identifiers before anything leaves the phone.
 *
 * Plain Kotlin, no Android classes, so it runs in unit tests.
 */
object Links {

    /** Query parameters that identify the person who shared, not the post. Removed from every link. */
    private val STRIP_ANYWHERE = setOf("igsh", "igshid", "fbclid", "mibextid")

    /** Same, but the names are too common: elsewhere "?s=" is often a search. Removed only on known platforms. */
    private val STRIP_ON_PLATFORMS = setOf("s", "t", "si", "ref_src", "ref_url", "rdid", "share_url", "sfnsn", "xmt", "slof")
    private const val STRIP_PREFIX = "utm_"

    // \p{Z} covers the no-break spaces French puts before "!" and "?"; \p{So} stops at an emoji.
    private val URL_RE = Regex("""https?://[^\s\p{Z}\p{So}<>"'«»“”…]+""", RegexOption.IGNORE_CASE)
    private const val TRAILING = ".,;:!?)]}’"

    /** The first http(s) link in [text], or null. Shares often wrap the link in other words. */
    fun firstUrl(text: String?): String? {
        if (text.isNullOrBlank()) return null
        val raw = URL_RE.find(text)?.value ?: return null
        return raw.trimEnd { it in TRAILING }
    }

    /** [url] without sharer identifiers and without a fragment. */
    fun clean(url: String): String {
        val noFragment = instagram(url.substringBefore('#'))
        val q = noFragment.indexOf('?')
        if (q < 0) return noFragment
        val base = noFragment.substring(0, q)
        val platform = platform(url)
        if (platform == "tiktok") return base        // a TikTok query never names the video, only the share
        val kept = noFragment.substring(q + 1)
            .split('&')
            .filter { it.isNotEmpty() }
            .filterNot { param ->
                val key = param.substringBefore('=').lowercase()
                key in STRIP_ANYWHERE || key.startsWith(STRIP_PREFIX) ||
                    (platform != null && key in STRIP_ON_PLATFORMS)
            }
        return if (kept.isEmpty()) base else base + "?" + kept.joinToString("&")
    }

    private val INSTAGRAM = Regex("""(https?://(?:www\.)?instagram\.com/)(?:[\w.]+/)?(p|reel|reels|tv)/([\w-]{11})[\w-]*/?""", RegexOption.IGNORE_CASE)

    /** Without the author's name, and without the long end a private profile adds to the post's 11-letter code. */
    private fun instagram(url: String) = INSTAGRAM.replace(url) { m -> "${m.groupValues[1]}${m.groupValues[2]}/${m.groupValues[3]}/" }

    /** The platform name the contract expects, from the link's host. */
    fun platform(url: String?): String? {
        val host = url?.substringAfter("://")?.substringBefore('/')?.substringBefore(':')?.lowercase()
            ?: return null
        val h = host.removePrefix("www.").removePrefix("m.")
        return when {
            h == "instagram.com" || h.endsWith(".instagram.com") -> "instagram"
            h == "facebook.com" || h.endsWith(".facebook.com") || h == "fb.watch" -> "facebook"
            h == "x.com" || h == "twitter.com" || h == "t.co" -> "x"
            h == "tiktok.com" || h.endsWith(".tiktok.com") -> "tiktok"
            h == "youtube.com" || h == "youtu.be" -> "youtube"
            h == "threads.net" || h == "threads.com" -> "threads"
            else -> null
        }
    }

    /** What we send for one shared or copied text: the cleaned link, the remaining words, the platform. */
    data class Shared(val url: String?, val text: String?, val platform: String?)

    fun parse(shared: String?): Shared {
        val raw = firstUrl(shared)
        val url = raw?.let(::clean)
        val words = shared?.let { if (raw != null) it.replace(raw, " ") else it }
            ?.let { rest -> URL_RE.replace(rest) { clean(it.value) } }      // a second link carries ids too
            ?.replace(Regex("\\s+"), " ")?.trim()?.ifEmpty { null }
        return Shared(url, words, platform(url))
    }

    /** What the bubble may do with the clipboard. Clipboards hold passwords and private messages. */
    sealed interface Clip {
        /** There is a link: send the link only, never the words around it. */
        data class Send(val url: String) : Clip
        /** No link: show the text and send nothing until the user asks for it. */
        data class Confirm(val text: String) : Clip
        data object Nothing : Clip
    }

    fun fromClipboard(text: String?): Clip {
        if (text.isNullOrBlank()) return Clip.Nothing
        return firstUrl(text)?.let { Clip.Send(clean(it)) } ?: Clip.Confirm(text.trim())
    }

    /**
     * The server address as typed, completed: "192.168.1.5:8100" becomes "http://192.168.1.5:8100".
     * Only the origin is kept. Null when it is not an address.
     */
    fun serverAddress(typed: String): String? {
        val t = typed.trim()
        val u = (if ("://" in t) t else "http://$t").toHttpUrlOrNull() ?: return null
        return u.newBuilder().encodedPath("/").query(null).fragment(null).build().toString().trimEnd('/')
    }

    /** The server's limits for a note (POST /v1/notes). */
    const val NOTE_MIN = 20
    const val NOTE_MAX = 500

    /** A source as typed or pasted: completed, without sharer identifiers. Null when it is not a web address. */
    fun source(typed: String): String? {
        val t = firstUrl(typed) ?: typed.trim().takeIf { it.isNotEmpty() && "://" !in it && ' ' !in it }?.let { "https://$it" }
        return t?.let(::clean)?.takeIf { it.toHttpUrlOrNull()?.host?.contains('.') == true }
    }

    /** The server sends links to open. Only web pages, never "intent:", "tel:", "file:" and the like. */
    fun isWeb(url: String): Boolean =
        url.startsWith("https://", ignoreCase = true) || url.startsWith("http://", ignoreCase = true)
}
