package app.concorde

import android.content.Context
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.encodeToString
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.IOException
import java.net.SocketTimeoutException
import java.util.concurrent.TimeUnit

// Shapes from the contract (docs/CONTRACT.md). Field names match the JSON exactly.

@Serializable
data class Source(val title: String = "", val url: String = "")

@Serializable
data class Signals(
    val impersonation: Boolean = false,
    @SerialName("copy_paste") val copyPaste: Boolean = false,
    val voting: Boolean = false,
    val burst: Double? = null,
)

@Serializable
data class Story(
    val id: String,
    val title: String = "",
    val claim: String = "",
    val status: String = "no_note",          // noted | under_review | no_note | no_agreement
    @SerialName("first_seen") val firstSeen: String? = null,
    val reports: Int = 0,
    val signals: Signals = Signals(),
)

/** One card. The contract has five types; each uses some of these fields. */
@Serializable
data class Card(
    val type: String,                         // note | under_review | factcheck | official | none
    @SerialName("note_id") val noteId: String? = null,
    val text: String? = null,
    val sources: List<Source> = emptyList(),
    val badge: String? = null,                // cross_side | soiree | early
    val meta: String? = null,
    val count: Int? = null,
    val ratings: Int? = null,                 // under_review: ratings of the note closest to a decision
    val needed: Int? = null,
    val publisher: String? = null,
    val service: String? = null,
    val headline: String? = null,
    val url: String? = null,
    val verdict: String? = null,
)

@Serializable
data class Match(val method: String = "none", val score: Double = 0.0)

/** Another story close to the post, with its community notes. [match] is null when it is only close. */
@Serializable
data class Similar(val story: Story, val score: Double = 0.0, val match: String? = null, val cards: List<Card> = emptyList())

@Serializable
data class ResolveResponse(
    val story: Story? = null, val match: Match = Match(), val cards: List<Card> = emptyList(), val similar: List<Similar> = emptyList(),
)

@Serializable
data class StoryResponse(
    val story: Story, val created: Boolean = false, val cards: List<Card> = emptyList(), val similar: List<Similar> = emptyList(),
)

/** Counts per side for a note that was decided. Nothing in it is about one person. */
@Serializable
data class Released(val cells: Map<String, Double> = emptyMap())

@Serializable
data class StoryNote(
    @SerialName("note_id") val noteId: String,
    val text: String = "",
    val sources: List<Source> = emptyList(),
    val status: String = "open",              // open | agreed | no_agreement
    val rated: Boolean = false,               // by this phone
    val released: Released? = null,
)

@Serializable
data class StoryExtra(val category: String? = null, val region: String? = null, val summary: String? = null)

@Serializable
data class FeedItem(
    val story: Story, val pick: String = "", val notes: List<StoryNote> = emptyList(),
    val cards: List<Card> = emptyList(), val extra: StoryExtra = StoryExtra(),
)

@Serializable
private data class StoryDetail(val notes: List<StoryNote> = emptyList())

@Serializable
private data class NoteState(val released: Released? = null, val simulated: Int = 0)

@Serializable
data class Event(
    val id: String, val title: String = "", val kind: String = "", val speaker: String? = null,
    val circle: String? = null, val city: String = "", val place: String = "",
    val starts: String, val ends: String, @SerialName("open_to") val openTo: String = "everyone",
    val seats: Int = 0, val going: Int = 0, val topics: List<String> = emptyList(),
    val description: String = "", val agenda: List<String> = emptyList(),
)

@Serializable
data class NoteRule(@SerialName("side_helpful") val sideHelpful: Double = 0.6)

/** A decided note's tally as the site draws it: one bar per side, and the mark each side must reach (percent). */
data class Agreement(
    val bars: List<Pair<String, Int>>, val mark: Int?, val helpful: Int = 0, val people: Int = 0, val simulated: Boolean = false,
) {
    val sided get() = bars.size == 2

    companion object {
        fun of(released: Released?, rule: NoteRule?, simulated: Boolean = false): Agreement? {
            val c = released?.cells ?: return null
            fun n(k: String) = c[k] ?: 0.0
            fun share(yes: Double, no: Double) = if (yes + no > 0) Math.round(100 * yes / (yes + no)).toInt() else null
            val a = share(n("A_yes"), n("A_no"))
            val b = share(n("B_yes"), n("B_no"))
            val bars = if (a != null && b != null) listOf("Side A" to a, "Side B" to b)
            else listOf("All raters" to (share(n("A_yes") + n("B_yes") + n("N_yes"), n("A_no") + n("B_no") + n("N_no")) ?: return null))
            val helpful = Math.round(n("A_yes") + n("B_yes") + n("N_yes")).toInt()
            val people = helpful + Math.round(n("A_no") + n("B_no") + n("N_no")).toInt()
            return Agreement(bars, rule?.let { Math.round(100 * it.sideHelpful).toInt() }, helpful, people, simulated)
        }
    }
}

/** A note the server drew for this phone to rate. */
@Serializable
data class QueueItem(
    @SerialName("note_id") val noteId: String,
    @SerialName("story_title") val storyTitle: String = "",
    @SerialName("post_text") val postText: String = "",
    @SerialName("note_text") val noteText: String = "",
    val sources: List<Source> = emptyList(),
)

@Serializable
data class QueueResponse(val notes: List<QueueItem> = emptyList())

@Serializable
private data class BallotRequest(
    @SerialName("note_id") val noteId: String, val requested: Boolean, val contribution: JsonObject,
)

/** GET /v1/health: what is real and what is a stand-in on this server. */
@Serializable
data class Health(
    val ok: Boolean = false, val mock: Boolean = false,
    val engine: String = "", val grouper: String = "", val data: Map<String, String> = emptyMap(),
    @SerialName("members_only") val membersOnly: Boolean = false,
    val rule: NoteRule? = null,
) {
    fun describe(): String {
        val parts = if (mock) listOf("mock server, fixed answers") else listOf(
            if (data.values.any { it.startsWith("backend/standin") }) "placeholder content" else "team content",
            if (engine.startsWith("stub")) "stub engine, no privacy yet" else "privacy engine",
        )
        return "Connected (${parts.joinToString("; ")})."
    }
}

@Serializable
private data class ResolveRequest(val text: String?, val url: String?, val platform: String?, val report: Boolean = true)

@Serializable
private data class StoryRequest(val claim: String, val url: String?, val platform: String?)

@Serializable
private data class JoinResponse(val token: String, val member: Boolean = false)

@Serializable
private data class JoinRequest(val invite: String)

@Serializable
private data class NoteRequest(@SerialName("story_id") val storyId: String, val text: String, val sources: List<Source>)

val json = Json { ignoreUnknownKeys = true; coerceInputValues = true; explicitNulls = true; encodeDefaults = true }

interface ConcordeApi {
    /** True when the answers come from fixtures bundled in the app, not from a server. */
    val offline: Boolean
    /** [report]: count this as a person asking about the story. False when we only try out a text. */
    suspend fun resolve(shared: Links.Shared, report: Boolean = true): ResolveResponse
    suspend fun createStory(claim: String, shared: Links.Shared): StoryResponse
    suspend fun writeNote(storyId: String, text: String, source: String)
    suspend fun queue(): List<QueueItem>
    /** [requested]: the server drew this note for us. False when the reader picked it. */
    suspend fun sendBallot(noteId: String, contribution: JsonObject, requested: Boolean = true)
    suspend fun feed(scope: String): List<FeedItem>
    suspend fun notes(storyId: String): List<StoryNote>
    suspend fun events(): List<Event>
    suspend fun agreement(noteId: String): Agreement?

    companion object {
        fun from(context: Context): ConcordeApi {
            val server = Prefs.serverUrl(context)
            return if (server.isBlank()) OfflineApi(context) else HttpApi(server, Prefs.tokens(context))
        }
    }
}

/** Where the random token lives. An interface, so HttpApi can be tested without a phone. */
interface TokenStore {
    fun get(): String?
    fun set(token: String)
    fun clear()
}

/** A problem we can show to the user. [code] is the HTTP status, or null when no answer came back. */
class ApiException(message: String, val code: Int? = null, cause: Throwable? = null) : IOException(message, cause)

/**
 * Talks to the backend over HTTP. Every request carries the random token from /v1/join.
 * If the server no longer knows the token (401), it joins again and retries once.
 */
class HttpApi(
    baseUrl: String,
    private val tokens: TokenStore,
    private val client: OkHttpClient = sharedClient,
) : ConcordeApi {
    override val offline = false
    private val base = baseUrl.trimEnd('/')
    private val joining = Mutex()

    private fun send(request: Request): String {
        val (code, body) = try {
            client.newCall(request).execute().use {
                // The tunnel itself answers when the laptop behind it is off.
                if (it.header("ngrok-error-code") != null) throw ApiException("the team server is offline")
                it.code to it.body?.string().orEmpty()
            }
        } catch (e: ApiException) {
            throw e
        } catch (e: SocketTimeoutException) {
            throw ApiException("the server did not answer in time", cause = e)
        } catch (e: IOException) {
            throw ApiException("the server cannot be reached", cause = e)
        }
        if (code !in 200..299) throw ApiException(
            when (code) {
                403 -> "this is for members: enter your invitation code in the app, under More"
                429 -> "that was too much at once, please try again later"
                else -> "the server answered with error $code"
            },
            code,
        )
        return body
    }

    private fun request(path: String): Request.Builder = try {
        // Our public address is an ngrok tunnel; without this header it may answer with a notice page.
        Request.Builder().url(base + path).header("ngrok-skip-browser-warning", "1")
    } catch (e: IllegalArgumentException) {
        throw ApiException("the server address is not valid", cause = e)
    }

    private suspend fun token(): String = joining.withLock {
        tokens.get() ?: decode<JoinResponse>(send(request("/v1/join").post("{}".toRequestBody(jsonType)).build()))
            .token.also(tokens::set)
    }

    private suspend fun call(path: String, body: String?): String = withContext(Dispatchers.IO) {
        suspend fun once(): String {
            val r = request(path).header("X-Concorde-Token", token())
            if (body != null) r.post(body.toRequestBody(jsonType))
            return send(r.build())
        }
        try {
            once()
        } catch (e: ApiException) {
            if (e.code != 401) throw e
            tokens.clear()
            once()
        }
    }

    private inline fun <reified T> decode(text: String): T = try {
        json.decodeFromString<T>(text)
    } catch (e: IllegalArgumentException) {       // SerializationException is one
        throw ApiException("the server's answer was not understood", cause = e)
    }

    override suspend fun resolve(shared: Links.Shared, report: Boolean): ResolveResponse =
        decode(call("/v1/resolve", json.encodeToString(ResolveRequest(shared.text, shared.url, shared.platform, report))))

    override suspend fun createStory(claim: String, shared: Links.Shared): StoryResponse =
        decode(call("/v1/stories", json.encodeToString(StoryRequest(claim, shared.url, shared.platform))))

    override suspend fun writeNote(storyId: String, text: String, source: String) {
        val title = source.substringAfter("://").substringBefore('/').removePrefix("www.")
        call("/v1/notes", json.encodeToString(NoteRequest(storyId, text, listOf(Source(title, source)))))
    }

    /** Makes this phone a member. It keeps its token, so a code cannot be used to rate a note twice. */
    suspend fun redeem(invite: String): Boolean =
        decode<JoinResponse>(call("/v1/join", json.encodeToString(JoinRequest(invite)))).member

    override suspend fun queue(): List<QueueItem> = decode<QueueResponse>(call("/v1/queue?n=20", null)).notes

    override suspend fun sendBallot(noteId: String, contribution: JsonObject, requested: Boolean) {
        call("/v1/ballots", json.encodeToString(BallotRequest(noteId, requested, contribution)))
    }

    override suspend fun feed(scope: String): List<FeedItem> = decode(call("/v1/feed?scope=$scope&n=10", null))

    override suspend fun notes(storyId: String): List<StoryNote> = decode<StoryDetail>(call("/v1/stories/$storyId?view=public", null)).notes

    override suspend fun events(): List<Event> = withContext(Dispatchers.IO) { decode(send(request("/v1/events").build())) }

    private var rule: NoteRule? = null

    override suspend fun agreement(noteId: String): Agreement? {
        val note = decode<NoteState>(call("/v1/notes/$noteId", null))
        val released = note.released ?: return null
        if (rule == null) rule = health().rule
        return Agreement.of(released, rule, note.simulated > 0)
    }

    /** Needs no token, so testing the address does not create one. */
    suspend fun health(): Health = withContext(Dispatchers.IO) { decode(send(request("/v1/health").build())) }

    private companion object {
        val jsonType = "application/json".toMediaType()
        val sharedClient: OkHttpClient by lazy {
            OkHttpClient.Builder().connectTimeout(4, TimeUnit.SECONDS).readTimeout(8, TimeUnit.SECONDS).build()
        }
    }
}

/**
 * No server set: answers come from assets/fixtures. A link listed in demo_links.json gets the
 * response file named there; any other link gets the "none" card. The card says it is offline data.
 */
class OfflineApi(private val context: Context) : ConcordeApi {
    override val offline = true

    private fun asset(name: String) = context.assets.open("fixtures/$name").bufferedReader().use { it.readText() }

    override suspend fun resolve(shared: Links.Shared, report: Boolean): ResolveResponse = withContext(Dispatchers.IO) {
        val links: Map<String, String> = json.decodeFromString(asset("demo_links.json"))
        val known = shared.url?.let { links[it] }
        when {
            known != null -> json.decodeFromString<ResolveResponse>(asset(known))
            shared.url == null && shared.text != null -> ResolveResponse(cards = listOf(Card("none")), similar = closest(shared.text))
            else -> json.decodeFromString<ResolveResponse>(asset("resolve_none.json"))
        }
    }

    /** The server compares meanings; without it, the bundled stories are compared by the words they share. */
    private suspend fun closest(text: String): List<Similar> {
        fun words(t: String) = Regex("\\p{L}{3,}|\\d{2,}").findAll(t.lowercase()).map { it.value }.toSet()
        val a = words(text)
        return feed("all").mapNotNull { f ->
            val b = words(f.story.claim)
            val share = if (a.isEmpty() || b.isEmpty()) 0.0 else a.intersect(b).size.toDouble() / a.union(b).size
            val notes = f.notes.filter { it.status == "agreed" }.map { Card("note", noteId = it.noteId, text = it.text, sources = it.sources, badge = "cross_side") }
            if (share < 0.1 || notes.isEmpty()) null else Similar(f.story, share, if (share > 0.6) "copy-pasta" else null, notes)
        }.sortedByDescending { it.score }.take(3)
    }

    override suspend fun createStory(claim: String, shared: Links.Shared): StoryResponse = withContext(Dispatchers.IO) {
        val r = json.decodeFromString<StoryResponse>(asset("stories_created.json"))
        r.copy(story = r.story.copy(claim = claim, title = claim.take(80)))
    }

    override suspend fun writeNote(storyId: String, text: String, source: String) = Unit      // nowhere to send it

    override suspend fun queue(): List<QueueItem> = withContext(Dispatchers.IO) {
        json.decodeFromString<QueueResponse>(asset("queue.json")).notes
    }

    override suspend fun sendBallot(noteId: String, contribution: JsonObject, requested: Boolean) = Unit     // nowhere to send it

    override suspend fun feed(scope: String): List<FeedItem> = withContext(Dispatchers.IO) { json.decodeFromString(asset("feed.json")) }

    override suspend fun notes(storyId: String): List<StoryNote> = feed("all").firstOrNull { it.story.id == storyId }?.notes.orEmpty()

    override suspend fun events(): List<Event> = withContext(Dispatchers.IO) { json.decodeFromString(asset("events.json")) }

    override suspend fun agreement(noteId: String): Agreement? =
        Agreement.of(feed("all").flatMap { it.notes }.firstOrNull { it.noteId == noteId }?.released, NoteRule(), simulated = true)
}

object Prefs {
    private fun p(c: Context) = c.getSharedPreferences("concorde", Context.MODE_PRIVATE)

    /** The public Concorde server, on Vercel. Settings can point the app at a laptop instead. */
    const val TEAM_SERVER = "https://concorde-app.vercel.app"

    /** The team server until someone changes it. Empty: offline demo data. */
    fun serverUrl(c: Context): String = p(c).getString("server_url", TEAM_SERVER).orEmpty()
    fun setServerUrl(c: Context, v: String) {
        if (v == serverUrl(c)) return
        p(c).edit().putString("server_url", v).remove("token").remove("member").apply()   // new server, new token
    }

    fun member(c: Context) = p(c).getBoolean("member", false)
    fun setMember(c: Context) = p(c).edit().putBoolean("member", true).apply()

    fun tokens(c: Context) = object : TokenStore {
        override fun get(): String? = p(c).getString("token", null)
        override fun set(token: String) = p(c).edit().putString("token", token).apply()
        override fun clear() = p(c).edit().remove("token").apply()
    }

    fun bubbleX(c: Context) = p(c).getInt("bubble_x", -1)          // -1: not placed yet
    fun bubbleY(c: Context) = p(c).getInt("bubble_y", 0)
    fun setBubble(c: Context, x: Int, y: Int) = p(c).edit().putInt("bubble_x", x).putInt("bubble_y", y).apply()

    fun screenDeclined(c: Context) = p(c).getBoolean("screen_declined", false)
    fun setScreenDeclined(c: Context, v: Boolean) = p(c).edit().putBoolean("screen_declined", v).apply()

    fun bubbleWanted(c: Context) = p(c).getBoolean("bubble_on", true)       // on as soon as Android allows it
    fun setBubbleWanted(c: Context, on: Boolean) = p(c).edit().putBoolean("bubble_on", on).apply()
}
