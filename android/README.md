# Suraksha Sakhi — Native Android Share Sheet & Floating Assistant

This Android module (`in.surakshasakhi.app`) registers **Suraksha Sakhi** directly inside the Android OS Share Sheet (alongside WhatsApp, Gmail, etc.) using `Intent.ACTION_SEND` and `Intent.ACTION_VIEW`.

## Features Included
- **System Share Sheet Integration (`AndroidManifest.xml` + `MainActivity.kt`):**
  - Appears in Android's Share menu for **PDF, HTML, and TXT files**, **Play Store app links**, and **selected text** (`text/plain`).
  - Shared files are read from Android's `ContentResolver`, sent to `/api/extract-pdf`, and routed straight into the Suraksha Sakhi audit workflow without manual copy-paste.
- **User-Initiated Floating Companion (`FloatingSakhiService.kt`):**
  - Optional overlay bubble toggled manually by the user (`SYSTEM_ALERT_WINDOW`) with zero silent background monitoring.

## Building an APK in Android Studio
1. Open `suraksha-sakhi/android` in **Android Studio**.
2. In `android/app/build.gradle.kts`, update `PORTAL_BASE_URL` to your deployed HTTPS server URL (defaults to `http://10.0.2.2:8000` for Android Emulator testing against local FastAPI).
3. Run **Build → Build Bundle(s) / APK(s) → Build APK(s)** or run directly on a connected device.
