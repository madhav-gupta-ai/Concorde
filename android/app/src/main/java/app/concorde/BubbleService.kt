package app.concorde

import android.animation.ValueAnimator
import android.annotation.SuppressLint
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.content.res.Configuration
import android.graphics.PixelFormat
import android.graphics.Rect
import android.os.Build
import android.os.IBinder
import android.provider.Settings
import android.view.Gravity
import android.view.MotionEvent
import android.view.ViewConfiguration
import android.view.WindowManager
import android.view.animation.DecelerateInterpolator
import android.widget.ImageView
import kotlin.math.abs
import kotlin.math.roundToInt

/**
 * The floating Concorde button: our logo, drawn over every app. At rest half of it is hidden behind the
 * edge of the screen, so it does not cover what you read. A touch slides it out; a moment later it tucks back.
 *
 * A tap opens the card on whatever link the user last copied. The bubble itself cannot see the screen (ScreenReader can, once, after Android has asked):
 * Android gives an overlay no access to other apps' content, and we do not use the Accessibility
 * service. Copy link, tap bubble: that is the honest flow.
 */
class BubbleService : Service() {

    private lateinit var wm: WindowManager
    private var bubble: ImageView? = null
    private lateinit var params: WindowManager.LayoutParams
    private var slide: ValueAnimator? = null
    private var onLeft = false

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        wm = getSystemService(WINDOW_SERVICE) as WindowManager
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            Prefs.setBubbleWanted(this, false)
            stopSelf()
            return START_NOT_STICKY
        }
        startInForeground()
        if (!Settings.canDrawOverlays(this)) {
            stopSelf()
            return START_NOT_STICKY
        }
        if (bubble == null) addBubble()
        return START_STICKY
    }

    private fun startInForeground() {
        val nm = getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(
            NotificationChannel(CHANNEL, getString(R.string.bubble_channel), NotificationManager.IMPORTANCE_MIN)
        )
        val hide = PendingIntent.getService(
            this, 1, Intent(this, BubbleService::class.java).setAction(ACTION_STOP),
            PendingIntent.FLAG_IMMUTABLE,
        )
        val open = PendingIntent.getActivity(
            this, 2, Intent(this, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE,
        )
        val n = Notification.Builder(this, CHANNEL)
            .setSmallIcon(R.drawable.ic_launcher_foreground)
            .setContentTitle(getString(R.string.app_name))
            .setContentText(getString(R.string.bubble_running))
            .setContentIntent(open)
            .addAction(Notification.Action.Builder(null, getString(R.string.bubble_hide), hide).build())
            .setOngoing(true)
            .build()
        if (Build.VERSION.SDK_INT >= 34) {
            startForeground(NOTIFICATION_ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE)
        } else {
            startForeground(NOTIFICATION_ID, n)
        }
    }

    @SuppressLint("ClickableViewAccessibility")
    private fun addBubble() {
        val size = dp(SIZE)
        val view = ImageView(this).apply {
            setImageResource(R.drawable.bubble)
            alpha = IDLE_ALPHA
            contentDescription = "Concorde: check the copied link. Press and hold to open the app"
        }
        params = WindowManager.LayoutParams(
            size, size,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
            PixelFormat.TRANSLUCENT,
        ).apply {
            gravity = Gravity.TOP or Gravity.START
        }
        place()

        val slop = ViewConfiguration.get(this).scaledTouchSlop
        var downX = 0f; var downY = 0f; var startX = 0; var startY = 0; var dragging = false
        view.setOnTouchListener { v, e ->
            when (e.actionMasked) {
                MotionEvent.ACTION_DOWN -> {
                    slide?.cancel()
                    v.removeCallbacks(tuck)
                    downX = e.rawX; downY = e.rawY; startX = params.x; startY = params.y
                    dragging = false
                    held = false
                    v.postDelayed(hold, ViewConfiguration.getLongPressTimeout().toLong())
                    v.alpha = 1f
                    true
                }
                MotionEvent.ACTION_MOVE -> {
                    val dx = e.rawX - downX; val dy = e.rawY - downY
                    if (!dragging && !held && (abs(dx) > slop || abs(dy) > slop)) {
                        dragging = true
                        v.removeCallbacks(hold)
                    }
                    if (dragging) {
                        params.x = (startX + dx).roundToInt().coerceIn(0, maxOf(0, screenWidth() - size))
                        params.y = clampY((startY + dy).roundToInt())
                        wm.updateViewLayout(v, params)
                    }
                    true
                }
                MotionEvent.ACTION_UP -> {
                    v.removeCallbacks(hold)
                    when {
                        dragging -> snapToEdge()
                        held -> comeOut()
                        else -> { comeOut(); openCard() }
                    }
                    true
                }
                MotionEvent.ACTION_CANCEL -> { v.removeCallbacks(hold); snapToEdge(); true }
                else -> false
            }
        }
        // Near the edge, a drag would otherwise be taken for Android's "back" swipe.
        if (Build.VERSION.SDK_INT >= 29) view.systemGestureExclusionRects = listOf(Rect(0, 0, size, size))
        wm.addView(view, params)
        bubble = view
        comeOut()                        // show itself once, so the user sees where it waits
    }

    /** Puts the bubble where the user left it, adjusted to the current screen. First start: top right. */
    private fun place() {
        val saved = Prefs.bubbleX(this)
        onLeft = saved == LEFT
        params.x = tuckedX()
        params.y = clampY(if (saved >= 0) Prefs.bubbleY(this) else dp(96))
    }

    /** Below the status bar and above the navigation bar, so the bubble can always be reached. */
    private fun clampY(y: Int) = y.coerceIn(dp(24), maxOf(dp(24), screenHeight() - params.height - dp(48)))

    override fun onConfigurationChanged(newConfig: Configuration) {
        super.onConfigurationChanged(newConfig)
        val view = bubble ?: return
        slide?.cancel()
        place()
        if (view.isAttachedToWindow) wm.updateViewLayout(view, params)
    }

    private fun tuckedX() = if (onLeft) -params.width / 2 else screenWidth() - params.width / 2
    private fun outX() = if (onLeft) dp(EDGE) else screenWidth() - params.width - dp(EDGE)

    private val tuck = Runnable {
        slideTo(tuckedX())
        bubble?.animate()?.alpha(IDLE_ALPHA)?.setDuration(300)?.start()
    }

    /** Fully visible, then half hidden again after a moment. */
    private fun comeOut() {
        val view = bubble ?: return
        view.animate().cancel()
        view.alpha = 1f
        slideTo(outX())
        view.removeCallbacks(tuck)
        view.postDelayed(tuck, OUT_MS)
    }

    /** After a drag it goes to the nearer side of the screen and stays there. */
    private fun snapToEdge() {
        onLeft = params.x + params.width / 2 < screenWidth() / 2
        Prefs.setBubble(this, if (onLeft) LEFT else RIGHT, params.y)
        comeOut()
    }

    private fun slideTo(target: Int) {
        val view = bubble ?: return
        slide?.cancel()
        slide = ValueAnimator.ofInt(params.x, target).apply {
            duration = 180
            interpolator = DecelerateInterpolator()
            addUpdateListener {
                params.x = it.animatedValue as Int
                if (view.isAttachedToWindow) wm.updateViewLayout(view, params)
            }
            start()
        }
    }

    private var held = false

    /** Press and hold: the app itself instead of the card. */
    private val hold = Runnable {
        held = true
        startActivity(Intent(this, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    }

    private fun openCard() {
        startActivity(
            Intent(this, CardActivity::class.java)
                .setAction(CardActivity.ACTION_FROM_BUBBLE)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK)
        )
    }

    private fun screenWidth(): Int =
        if (Build.VERSION.SDK_INT >= 30) wm.currentWindowMetrics.bounds.width()
        else resources.displayMetrics.widthPixels

    private fun screenHeight(): Int =
        if (Build.VERSION.SDK_INT >= 30) wm.currentWindowMetrics.bounds.height()
        else resources.displayMetrics.heightPixels

    private fun dp(v: Int) = (v * resources.displayMetrics.density).roundToInt()

    override fun onDestroy() {
        slide?.cancel()
        bubble?.let {
            it.removeCallbacks(tuck)
            it.removeCallbacks(hold)
            wm.removeView(it)
        }
        bubble = null
        super.onDestroy()
    }

    companion object {
        private const val CHANNEL = "bubble"
        private const val NOTIFICATION_ID = 7
        private const val ACTION_STOP = "app.concorde.STOP_BUBBLE"
        private const val IDLE_ALPHA = 0.8f        // half of it is hidden, so what is left may be clearer
        private const val SIZE = 68                // dp, with the glow (res/drawable/bubble.xml)
        private const val OUT_MS = 1500L
        private const val LEFT = 0                 // saved side; -1 means never placed
        private const val RIGHT = 1
        private const val EDGE = 4               // dp between the bubble and the side of the screen

        fun start(c: Context) {
            Prefs.setBubbleWanted(c, true)
            c.startNow(Intent(c, BubbleService::class.java))
        }

        fun stop(c: Context) {
            Prefs.setBubbleWanted(c, false)
            c.stopService(Intent(c, BubbleService::class.java))
        }
    }
}

/**
 * Starts a service that will put itself in the foreground. From a visible screen a plain start is allowed, and has no
 * deadline: with startForegroundService, Android kills the app when a slow phone needs more than a few seconds.
 */
fun Context.startNow(service: Intent) {
    try {
        startService(service)
    } catch (e: IllegalStateException) {       // no screen of ours is visible
        startForegroundService(service)
    }
}
