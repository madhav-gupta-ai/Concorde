# Concorde

Concorde is a citizen-led layer of community notes over existing social platforms. A citizen shares a post to Concorde from the phone's share menu (or reads it with the browser extension), sees the notes other citizens wrote about it, and rates them. A note is shown only when people who usually disagree both rate it helpful, and each person's political leaning is meant to be computed on their own phone and never sent anywhere. Reports of the same claim are grouped into stories on a public Watchlist, which tells citizens and public services what is spreading. The live web app is at **[concorde-app.vercel.app](https://concorde-app.vercel.app)**, and the pitch deck is at [/pitch](https://concorde-app.vercel.app/pitch/).

Built in three days by team LIXIES (D4-22) for Challenge 4, "building a sustainable citizen-led monitoring network", of the **Adopt AI Disinformation and Democratic Sovereignty Hackathon (2026)** at the **Grand Palais, Paris**.

<p align="center">
  <img src="assets/demo.gif" alt="Concorde demo: a fake post about pain au chocolat, Concorde notes next to the post in the browser, on the phone and on the website, and a note shown because both camps found it helpful" width="640">
</p>
<p align="center"><a href="demo.mp4">Demo video with sound (demo.mp4)</a></p>

## How it works

One FastAPI server holds the stories, the notes and the report counts. Every client talks to it over the same JSON API ([docs/CONTRACT.md](docs/CONTRACT.md)), so a note written on the website shows up on the phone, in the extension and on the iPhone share page.

```mermaid
flowchart LR
  A[Android app<br>share menu, floating logo] --> S
  E[Browser extension<br>Instagram, Facebook] --> S
  I[iPhone share page<br>/share] --> S
  W[Web app<br>stories, Watchlist, rate] --> S
  S[FastAPI server<br>backend/v1] --> G[grouping/<br>claim to story]
  S --> D[(SQLite<br>stories, notes, reports)]
```

| Part | Folder | What it does |
|---|---|---|
| Web app | `backend/v1/static/` | Stories feed, Watchlist, partner view, rating queue, note writing, events. Plain HTML, one stylesheet and one script, served by the server |
| Server | `backend/v1/` | Matches a shared link or text to a story, counts reports, serves notes, applies the agreement rule, flags fast-spreading stories as high risk |
| Android app | `android/` | Kotlin and Compose. Share a post to Concorde, or tap the floating logo over another app; the note opens on top. Reads text in a picture with on-device OCR |
| Browser extension | `extension/` | Puts the notes under posts on Instagram and Facebook. Downloads the whole list of noted posts in one request and matches locally, so the server never learns what you read |
| iPhone share page | `share/` | The extension's panel as a page, opened from an iOS Shortcut in the share menu. iOS lets no app read another, so sharing is the only way in |
| Story matching | `grouping/` | Groups posts that carry the same claim (D3lta's method with MiniLM embeddings). The server falls back to word overlap when its dependencies are not installed |
| Privacy simulation | `sim/` | The bridging model trained by a token walking between users, with noise added to each contribution (after Cyffers & Bellet, AISTATS 2022), measured against exact training |
| Pitch | `public/pitch/` | The final pitch deck and video |
| Earlier prototype | `web/`, `backend/app/`, `seed/`, `contracts/` | Pictora, a fictional photo feed with the Concorde layer on top, and its read-only API |

The agreement rule: a note is shown when at least 60% of each side found it helpful. In the deployed version the server still sees individual ratings; the private counting exists only in the simulation.

## Setup

Python 3.12+:

```
pip install -r requirements.txt
```

`pip install -r grouping/requirements.txt` adds the embedding-based story matching (it brings PyTorch). The Android app builds with JDK 17 and the Android SDK; the extension and the share page need no build.

## Usage

```
python -m uvicorn backend.v1.main:app --port 8100       # web app and API on http://localhost:8100
python -m pytest backend/tests grouping                  # server and matching tests
python sim/sweep_n.py                                    # privacy sweep, writes sim/out/sweep/
```

| Client | How to run it |
|---|---|
| Web app | open [concorde-app.vercel.app](https://concorde-app.vercel.app), or `http://localhost:8100` with the server above |
| Android | install the APK from the [android-latest release](https://github.com/madhav-gupta-ai/Concorde/releases/tag/android-latest) (built by GitHub Actions), or `cd android && ./gradlew assembleDebug`. It uses the Vercel server; More → Server switches to a laptop |
| Extension | `chrome://extensions` → Developer mode → Load unpacked → `extension/`. The popup sets the server (default: the Vercel one) |
| iPhone | open `/share/` on the server; [share/README.md](share/README.md) explains the Shortcut |
| Pitch | `/pitch/` on the server: arrow keys or click to advance, F for full screen |

The Vercel deployment runs the same server from `vercel_app.py` with its database in `/tmp`, so notes and ratings written by visitors last only until Vercel starts a new instance. `npx vercel deploy --prod` from the repository root redeploys it.

## Results

The privacy simulation answers one question: does the noisy, decentralised training make the same show/hide decision for each note as exact training? On generated ratings it does for most notes once there are a few thousand users, and the agreement grows with the number of users because the tolerable noise grows with its square root. With a few hundred users, a strong privacy guarantee and accurate decisions do not hold together. Full tables and figures are in [sim/out/sweep/README.md](sim/out/sweep/README.md).

<p align="center"><img src="sim/out/sweep/e2_fixed_eps.png" alt="Agreement with exact training against the number of users, at a fixed privacy budget" width="640"></p>

All stories, posts, notes, accounts, events and member counts in the app are invented, most of the text was drafted by a language model, and the ratings and report counts are generated. Talks on the Events page that name real organisations do not exist. [CREDITS.md](CREDITS.md) lists every third-party element and what is simulated.

## Acknowledgements

- Prakhar Tiwari: the Android app
- Áron Bán-Szabó: the privacy simulation and the browser extension
- Sarah Rouphael: story matching and the dataset
- Madhav Gupta: the server, the Watchlist, the website and integration
- [Cyffers & Bellet, "Privacy Amplification by Decentralization" (AISTATS 2022)](https://proceedings.mlr.press/v151/cyffers22a.html): the token-walk privacy model
- [D3lta](https://github.com/VIGINUM-FR/D3lta) (VIGINUM): the method behind the story matching
- [Polis openData](https://github.com/compdemocracy/openData): real opinion data used to test the simulation at scale (CC BY 4.0)

## License

The code is released under the [MIT License](LICENSE), © 2026 Madhav Gupta, Prakhar Tiwari, Áron Bán-Szabó and Sarah Rouphael. The third-party libraries, datasets and logos listed in [CREDITS.md](CREDITS.md) remain the property of their respective owners.
