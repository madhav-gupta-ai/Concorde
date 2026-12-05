package app.concorde

import android.app.Activity
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.Bitmap
import android.graphics.PixelFormat
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.ImageReader
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionConfig
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import androidx.core.content.IntentCompat
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.suspendCancellableCoroutine
import kotlinx.coroutines.withTimeoutOrNull
import kotlin.coroutines.resume
import kotlin.coroutines.resumeWithException

/**
 * Takes one picture of the screen, after Android has asked the user, and stops at once. The picture is read on the
 * phone and thrown away: it is never stored or sent. Android wants a foreground service for this, hence the class.
 */
class ScreenReader : Service() {
    private val main = Handler(Looper.getMainLooper())
    private var projection: MediaProjection? = null
    private var display: VirtualDisplay? = null
    private var reader: ImageReader? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val permission = intent?.let { IntentCompat.getParcelableExtra(it, PERMISSION, Intent::class.java) }
        getSystemService(NotificationManager::class.java)
            .createNotificationChannel(NotificationChannel(CHANNEL, "Reading a post", NotificationManager.IMPORTANCE_MIN))
        val n = Notification.Builder(this, CHANNEL).setSmallIcon(R.drawable.ic_launcher_foreground).setContentTitle("Reading the post on your screen").build()
        if (Build.VERSION.SDK_INT >= 29) startForeground(ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION) else startForeground(ID, n)
        if (permission == null) finish(null) else runCatching { capture(permission) }.onFailure { finish(null) }
        return START_NOT_STICKY
    }

    private fun capture(permission: Intent) {
        val metrics = resources.displayMetrics
        val (w, h) = screenSize(this)
        val p = getSystemService(MediaProjectionManager::class.java).getMediaProjection(Activity.RESULT_OK, permission)
        projection = p
        p.registerCallback(object : MediaProjection.Callback() {}, main)       // Android 14 refuses without one
        val r = ImageReader.newInstance(w, h, PixelFormat.RGBA_8888, 2)
        reader = r
        display = p.createVirtualDisplay("concorde", w, h, metrics.densityDpi, DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR, r.surface, null, main)
        poll(r, SETTLE_MS, 0)
    }

    /** The first frames may still show Android's question closing, so the newest one after a moment is taken. */
    private fun poll(r: ImageReader, wait: Long, tries: Int) {
        main.postDelayed({
            val image = runCatching { r.acquireLatestImage() }.getOrNull()
            when {
                image != null -> finish(
                    image.use {
                        val plane = it.planes[0]
                        val wide = Bitmap.createBitmap(plane.rowStride / plane.pixelStride, it.height, Bitmap.Config.ARGB_8888)
                        wide.copyPixelsFromBuffer(plane.buffer)
                        Bitmap.createBitmap(wide, 0, 0, it.width, it.height)
                    },
                )
                tries < 20 -> poll(r, 150, tries + 1)
                else -> finish(null)
            }
        }, wait)
    }

    private fun finish(picture: Bitmap?) {
        display?.release()
        reader?.close()
        projection?.stop()
        waiting?.complete(picture)
        waiting = null
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    companion object {
        private const val CHANNEL = "screen"
        private const val ID = 8
        private const val PERMISSION = "permission"
        private const val SETTLE_MS = 900L
        private var waiting: CompletableDeferred<Bitmap?>? = null

        /** Android's own question. From Android 14 it would offer "a single app" first; we need the screen as it is. */
        fun question(c: Context): Intent {
            val m = c.getSystemService(MediaProjectionManager::class.java)
            return if (Build.VERSION.SDK_INT >= 34) m.createScreenCaptureIntent(MediaProjectionConfig.createConfigForDefaultDisplay())
            else m.createScreenCaptureIntent()
        }

        /** The post's text on the screen right now, best guess first. Empty when nothing could be read. */
        suspend fun read(c: Context, permission: Intent): List<String> {
            val answer = CompletableDeferred<Bitmap?>()
            waiting = answer
            c.startNow(Intent(c, ScreenReader::class.java).putExtra(PERMISSION, permission))
            val picture = withTimeoutOrNull(15_000) { answer.await() } ?: return emptyList()
            return try {
                ScreenText.pick(recognise(picture), picture.height)
            } finally {
                picture.recycle()
            }
        }

        private suspend fun recognise(picture: Bitmap): List<ScreenText.Line> = suspendCancellableCoroutine { go ->
            val client = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
            client.process(InputImage.fromBitmap(picture, 0))
                .addOnSuccessListener { found ->
                    go.resume(found.textBlocks.flatMap { it.lines }.mapNotNull { l -> l.boundingBox?.let { ScreenText.Line(l.text, it.left, it.top, it.right, it.bottom) } })
                }
                .addOnFailureListener { go.resumeWithException(it) }
                .addOnCompleteListener { client.close() }
        }

        private fun screenSize(c: Context): Pair<Int, Int> {
            val wm = c.getSystemService(android.view.WindowManager::class.java)
            if (Build.VERSION.SDK_INT >= 30) return wm.maximumWindowMetrics.bounds.let { it.width() to it.height() }
            val m = android.util.DisplayMetrics()
            @Suppress("DEPRECATION") wm.defaultDisplay.getRealMetrics(m)
            return m.widthPixels to m.heightPixels
        }
    }
}
