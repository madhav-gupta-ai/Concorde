# Concorde for Android

Owner: Prakhar. Kotlin and Compose, minSdk 26. API: `docs/CONTRACT.md`.

Share a post to Concorde, or copy its link and tap the floating bubble: a card opens over the app you are in,
with the citizen note, its sources and its status. The Rate tab shows notes the server drew for this phone.

## Build and install

```
cd android
./gradlew testDebugUnitTest assembleDebug      # needs JDK 17 and ANDROID_HOME (SDK 35)
```

The APK is `app/build/outputs/apk/debug/app-debug.apk`. Copy it to the phone, open it, allow the install.

- "App not installed": uninstall the old Concorde first.
- "Display over other apps" greyed out: Settings → Apps → Concorde → ⋮ → "Allow restricted settings".

## Connect to the server

1. On a laptop on the same hotspot as the phone: `scripts/run.sh`.
2. In the phone's browser, open `http://<laptop IP>:8100/v1/health`. If that fails it is the network or the firewall, not the app.
3. In the app: More → Server → type the address → "Save and test". A new install uses the team server by itself; an empty address means offline demo data.

Without a laptop: a new install already uses the public server, `https://concorde-app.vercel.app`. On it, notes and ratings written by visitors last only until Vercel starts a new instance.

An empty address means offline demo data, labelled on screen. If the server fails, the app says so; it never switches to offline data silently.

## What is real and what is a stand-in

| Real | Stand-in |
|---|---|
| Share target, bubble, cards, claim box, rate queue, HTTP | Stories, posts and notes, until `data/` is filled |
| Sharer identifiers are removed from links on the phone | The ballot (`Ballot.kt`): sent in the clear, **not private**, until `privacy/PROTOCOL.md` exists. The Rate tab says so |
| The bubble sends only the link from the clipboard; other text needs a tap first | The rater's side: always "no profile" |

The bubble cannot see the screen by itself. When a post has no note, the app can take one picture of the screen: Android asks each time, the phone reads the text, and only text is sent. "Last problem" under More keeps the last error and the last share on the phone, for testing; it is never sent.

## Test against a running server

`LiveServerTest` runs the demo flow through the app's own HTTP code. It writes to the database, so give the server a throwaway one:

```
CONCORDE_PANEL=5 CONCORDE_DB=/tmp/live.db PORT=8137 scripts/run.sh
CONCORDE_LIVE=http://127.0.0.1:8137 ./gradlew testDebugUnitTest      # in android/
```
