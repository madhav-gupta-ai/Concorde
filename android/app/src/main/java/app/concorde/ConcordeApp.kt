package app.concorde

import android.app.Application
import android.content.Context
import android.content.Intent
import androidx.core.content.pm.ShortcutInfoCompat
import androidx.core.content.pm.ShortcutManagerCompat
import androidx.core.graphics.drawable.IconCompat

/** Keeps the last crash, so it can be read on the phone: we have no logcat during development. */
class ConcordeApp : Application() {
    override fun onCreate() {
        super.onCreate()
        val system = Thread.getDefaultUncaughtExceptionHandler()
        Thread.setDefaultUncaughtExceptionHandler { thread, e ->
            runCatching { Problems.saveError(this, "Crash", e) }
            system?.uncaughtException(thread, e)
        }
        runCatching { offerInShareMenu(this) }       // a convenience: never a reason not to start
    }

    companion object {
        /**
         * Asks Android to suggest Concorde in the first row of the share menu. Android ranks that row by use,
         * so this is called again after each share. It says only "used once more", not what was shared.
         */
        fun offerInShareMenu(c: Context) {
            ShortcutManagerCompat.pushDynamicShortcut(
                c,
                ShortcutInfoCompat.Builder(c, "check")
                    .setShortLabel(c.getString(R.string.share_shortcut))
                    .setIcon(IconCompat.createWithResource(c, R.mipmap.ic_launcher))
                    .setIntent(Intent(c, MainActivity::class.java).setAction(Intent.ACTION_VIEW))
                    .setCategories(setOf("app.concorde.category.CHECK"))
                    .setLongLived(true)
                    .build(),
            )
        }
    }
}

/**
 * The "Last problem" box on the home screen: the last error, and the last share exactly as the other
 * app sent it. Both stay in this app's private storage and are never sent anywhere.
 */
object Problems {
    private const val MAX = 6000
    private fun p(c: Context) = c.getSharedPreferences("problems", Context.MODE_PRIVATE)

    fun saveError(c: Context, what: String, e: Throwable) {
        // commit, not apply: after a crash the process is about to die.
        p(c).edit().putString("error", "$what\n${e.stackTraceToString()}".take(MAX)).commit()
    }

    fun saveShare(c: Context, text: String) = p(c).edit().putString("share", text.take(MAX)).apply()

    fun error(c: Context): String? = p(c).getString("error", null)
    fun share(c: Context): String? = p(c).getString("share", null)
    fun clear(c: Context) = p(c).edit().clear().apply()
}
