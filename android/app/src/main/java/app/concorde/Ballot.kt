package app.concorde

import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive

/** Turns one rating into what leaves the phone. Everything else about the rating stays in memory and is dropped. */
interface BallotEncoder {
    /** [side] is "A", "B", or null for a rater with no profile. */
    fun encode(side: String?, helpful: Boolean): JsonObject

    /** Shown next to the buttons when this encoder is a stand-in. Null once it is the real protocol. */
    val warning: String?
}

/**
 * Stand-in until privacy/PROTOCOL.md exists: the stub ballot of docs/CONTRACT.md, section 6.
 * A one-hot vector with no noise. It is NOT private: the server can read the rating.
 * Replace it with a port of privacy.api.encode.
 */
object StubEncoder : BallotEncoder {
    private val CELLS = listOf("A_yes", "A_no", "B_yes", "B_no", "N_yes", "N_no")

    override val warning = "Test version: the private ballot is not built in yet. The server can read your rating."

    override fun encode(side: String?, helpful: Boolean): JsonObject {
        val cell = "${if (side == "A" || side == "B") side else "N"}_${if (helpful) "yes" else "no"}"
        return JsonObject(
            mapOf(
                "protocol" to JsonPrimitive("stub-onehot"),
                "v" to JsonArray(CELLS.map { JsonPrimitive(if (it == cell) 1 else 0) }),
            ),
        )
    }
}
