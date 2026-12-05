package app.concorde

import kotlinx.coroutines.runBlocking
import okhttp3.OkHttpClient
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import okhttp3.mockwebserver.SocketPolicy
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Before
import org.junit.Test
import java.util.concurrent.TimeUnit

class HttpApiTest {
    private class MemoryTokens(var value: String? = null) : TokenStore {
        override fun get() = value
        override fun set(token: String) { value = token }
        override fun clear() { value = null }
    }

    private val server = MockWebServer()
    private val tokens = MemoryTokens()
    private val post = Links.parse("Regarde https://www.instagram.com/p/DAbc123/?igsh=SHARER&utm_source=SHARER")

    private fun api() = HttpApi(
        server.url("/").toString(), tokens,
        OkHttpClient.Builder().readTimeout(300, TimeUnit.MILLISECONDS).build(),
    )

    private fun answer(body: String, code: Int = 200) = server.enqueue(MockResponse().setResponseCode(code).setBody(body))
    private val none = """{"story": null, "match": {"method": "none", "score": 0}, "cards": [{"type": "none"}]}"""

    @Before fun start() = server.start()
    @After fun stop() = server.shutdown()

    @Test
    fun joinsOnceAndReusesTheToken() = runBlocking {
        answer("""{"token": "T1"}"""); answer(none); answer(none)
        val api = api()
        api.resolve(post)
        assertEquals("none", api.resolve(post).cards.single().type)
        val r = List(3) { server.takeRequest() }
        assertEquals(listOf("/v1/join", "/v1/resolve", "/v1/resolve"), r.map { it.path })
        assertNull(r[0].getHeader("X-Concorde-Token"))
        assertTrue(r.all { it.getHeader("ngrok-skip-browser-warning") == "1" })
        assertEquals(listOf("T1", "T1"), r.drop(1).map { it.getHeader("X-Concorde-Token") })
    }

    @Test
    fun rejoinsAndRetriesOnceWhenTheTokenIsUnknown() = runBlocking {
        tokens.value = "OLD"
        answer("{}", 401); answer("""{"token": "NEW"}"""); answer(none)
        api().resolve(post)
        assertEquals("NEW", tokens.value)
        val r = List(3) { server.takeRequest() }
        assertEquals(listOf("/v1/resolve", "/v1/join", "/v1/resolve"), r.map { it.path })
        assertEquals("NEW", r[2].getHeader("X-Concorde-Token"))
        assertEquals(r[0].body.readUtf8(), r[2].body.readUtf8())
    }

    @Test
    fun givesUpAfterASecond401() {
        tokens.value = "OLD"
        answer("{}", 401); answer("""{"token": "NEW"}"""); answer("{}", 401)
        assertEquals(401, failure().code)
        assertEquals(3, server.requestCount)
    }

    @Test
    fun serverErrorTimeoutAndNonsenseAreErrors() {
        tokens.value = "T"
        answer("oops", 500)
        assertEquals(500, failure().code)
        server.enqueue(MockResponse().setSocketPolicy(SocketPolicy.NO_RESPONSE))
        assertNull(failure().code)
        answer("<html>hotel wifi login</html>")
        assertNull(failure().code)
    }

    @Test
    fun aSleepingLaptopBehindTheTunnelIsExplained() {
        tokens.value = "T"
        server.enqueue(MockResponse().setResponseCode(404).setHeader("ngrok-error-code", "ERR_NGROK_3200").setBody("<html>"))
        assertEquals("the team server is offline", failure().message)
    }

    @Test
    fun anInvitationKeepsTheToken() = runBlocking {
        tokens.value = "T"
        answer("""{"token": "T", "member": true}""")
        assertTrue(api().redeem("ABCDE-FGHJK"))
        val r = server.takeRequest()
        assertEquals("T", r.getHeader("X-Concorde-Token"))
        assertEquals("""{"invite":"ABCDE-FGHJK"}""", r.body.readUtf8())
        assertEquals("T", tokens.value)
        answer("""{"token": "T"}""")                 // a server without memberships
        assertFalse(api().redeem("X"))
    }

    @Test
    fun aBadAddressIsAnErrorToo() {
        try {
            runBlocking { HttpApi("not an address", tokens).resolve(post) }
            fail()
        } catch (e: ApiException) {
            assertNull(e.code)
        }
    }

    @Test
    fun nothingAboutTheSharerLeavesThePhone() = runBlocking {
        tokens.value = "T"
        answer(none)
        answer("""{"story": {"id": "u1"}, "created": true, "cards": [{"type": "none"}]}""")
        val api = api()
        api.resolve(post)
        assertTrue(api.createStory("a claim", post).created)
        repeat(2) {
            val body = server.takeRequest().body.readUtf8()
            assertTrue(body, body.contains("https://www.instagram.com/p/DAbc123/"))
            assertFalse(body, body.contains("SHARER") || body.contains("igsh") || body.contains("utm_"))
        }
    }

    private fun failure(): ApiException = try {
        runBlocking { api().resolve(post) }
        throw AssertionError("expected an error")
    } catch (e: ApiException) {
        e
    }

    @Test
    fun readsTheFeedAndTheSimilarNotes() = runBlocking {
        tokens.value = "T"
        answer("""[{"story": {"id": "s1", "title": "T", "status": "noted", "reports": 2567}, "scope": "france", "pick": "trending",
            "notes": [{"note_id": "n1", "text": "N", "sources": [], "status": "agreed", "rated": false}], "cards": [], "extra": {"category": "images", "region": null}}]""")
        val item = api().feed("france").single()
        assertEquals("/v1/feed?scope=france&n=10", server.takeRequest().path)
        assertEquals(listOf("s1", "n1", "images"), listOf(item.story.id, item.notes.single().noteId, item.extra.category))

        answer("""{"story": null, "cards": [{"type": "none"}], "similar": [{"story": {"id": "s2"}, "score": 0.7, "match": null,
            "cards": [{"type": "note", "text": "N"}]}]}""")
        val near = api().resolve(post).similar.single()
        assertNull(near.match)
        assertEquals("note", near.cards.single().type)
    }

    @Test
    fun aVoteFromTheFeedIsNotMarkedAsRequested() = runBlocking {
        tokens.value = "T"
        answer("""{"accepted": true}""")
        api().sendBallot("n1", StubEncoder.encode(null, true), requested = false)
        assertTrue(server.takeRequest().body.readUtf8().contains("\"requested\":false"))
    }

    @Test
    fun drawsTheTallyOfADecidedNote() {
        val cells = mapOf("A_yes" to 80.0, "A_no" to 20.0, "B_yes" to 13.0, "B_no" to 7.0, "N_yes" to 0.0, "N_no" to 0.0)
        assertEquals(Agreement(listOf("Side A" to 80, "Side B" to 65), 60, 93, 120), Agreement.of(Released(cells), NoteRule(0.6)))
        assertEquals(Agreement(listOf("All raters" to 75), null, 3, 4), Agreement.of(Released(mapOf("N_yes" to 3.0, "N_no" to 1.0)), null))
        assertNull(Agreement.of(null, NoteRule()))             // posted by the team: nothing was counted
        assertNull(Agreement.of(Released(), NoteRule()))
    }
}
