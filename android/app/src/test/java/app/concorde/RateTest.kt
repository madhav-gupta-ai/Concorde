package app.concorde

import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.serialization.json.JsonObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class RateTest {
    private class FakeApi(var failWith: ApiException? = null) : ConcordeApi {
        override val offline = false
        val sent = mutableListOf<Pair<String, String>>()
        override suspend fun resolve(shared: Links.Shared, report: Boolean) = ResolveResponse()
        override suspend fun createStory(claim: String, shared: Links.Shared) = StoryResponse(Story("s"))
        override suspend fun writeNote(storyId: String, text: String, source: String) = Unit
        override suspend fun queue() = listOf(QueueItem("n1"), QueueItem("n2"), QueueItem("n3"))
        override suspend fun sendBallot(noteId: String, contribution: JsonObject, requested: Boolean) {
            failWith?.let { throw it }
            sent += noteId to contribution.toString()
        }
        override suspend fun feed(scope: String) = emptyList<FeedItem>()
        override suspend fun notes(storyId: String) = emptyList<StoryNote>()
        override suspend fun events() = emptyList<Event>()
        override suspend fun agreement(noteId: String): Agreement? = null
    }

    private val api = FakeApi()
    private val model = RateModel(CoroutineScope(Dispatchers.Unconfined), { api }).also { it.load() }
    private fun ids() = model.notes.map { it.noteId }

    /** The exact objects backend/v1/stubs.py builds and accepts. */
    @Test
    fun stubBallotMatchesTheServer() {
        fun v(side: String?, helpful: Boolean) = StubEncoder.encode(side, helpful).toString()
        assertEquals("""{"protocol":"stub-onehot","v":[0,0,0,0,1,0]}""", v(null, true))
        assertEquals("""{"protocol":"stub-onehot","v":[0,0,0,0,0,1]}""", v(null, false))
        assertEquals("""{"protocol":"stub-onehot","v":[1,0,0,0,0,0]}""", v("A", true))
        assertEquals("""{"protocol":"stub-onehot","v":[0,0,0,1,0,0]}""", v("B", false))
    }

    @Test
    fun ratingSendsTheBallotAndMovesOn() {
        model.rate(model.notes[0], true)
        assertEquals(listOf("n1" to StubEncoder.encode(null, true).toString()), api.sent)
        assertEquals(listOf("n2", "n3"), ids())
        model.skip(model.notes[0])
        assertEquals(listOf("n3"), ids())
        assertEquals(1, api.sent.size)
    }

    @Test
    fun aClosedNoteIsSkippedAndAFailureKeepsTheNote() {
        api.failWith = ApiException("closed", 409)
        model.rate(model.notes[0], true)
        assertEquals(listOf("n2", "n3"), ids())
        api.failWith = ApiException("the server cannot be reached")
        model.rate(model.notes[0], true)
        assertEquals(listOf("n2", "n3"), ids())
        assertTrue(model.message!!.contains("cannot be reached"))
        assertFalse(model.busy)
    }
}
