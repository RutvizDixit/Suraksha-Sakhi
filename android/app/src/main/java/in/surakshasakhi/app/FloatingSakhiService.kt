package `in`.surakshasakhi.app

import android.app.Service
import android.content.Intent
import android.graphics.Color
import android.graphics.PixelFormat
import android.os.Build
import android.os.IBinder
import android.view.Gravity
import android.view.WindowManager
import android.widget.Button

/**
 * User-initiated floating companion button (Slide 4 & Slide 7).
 * Only starts when explicitly requested by the user; performs zero silent background monitoring.
 */
class FloatingSakhiService : Service() {

    private var windowManager: WindowManager? = null
    private var floatingButton: Button? = null

    override fun onCreate() {
        super.onCreate()
        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager

        val overlayType = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
        } else {
            @Suppress("DEPRECATION")
            WindowManager.LayoutParams.TYPE_PHONE
        }

        val params = WindowManager.LayoutParams(
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            overlayType,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.BOTTOM or Gravity.END
            x = 28
            y = 140
        }

        floatingButton = Button(this).apply {
            text = "Ask Sakhi"
            setBackgroundColor(Color.parseColor("#0B2447"))
            setTextColor(Color.WHITE)
            setPadding(28, 16, 28, 16)
            setOnClickListener {
                val launch = Intent(this@FloatingSakhiService, MainActivity::class.java).apply {
                    addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                }
                startActivity(launch)
            }
        }

        windowManager?.addView(floatingButton, params)
    }

    override fun onDestroy() {
        super.onDestroy()
        floatingButton?.let { windowManager?.removeView(it) }
        floatingButton = null
    }

    override fun onBind(intent: Intent?): IBinder? = null
}
