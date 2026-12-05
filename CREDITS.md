# Credits

The hackathon rules require every third-party or pre-existing element to be credited. Uncredited
third-party content disqualifies the deliverable. Add a line here in the same commit that adds the material.

## Research

- Edwige Cyffers and Aurélien Bellet, "Privacy Amplification by Decentralization", AISTATS 2022.
  The token-walk summation in `sim/` follows this paper. A copy is in `docs/`.
- Bridging-based ranking of community notes (the matrix-factorization model with a note intercept and a
  viewpoint factor) follows the publicly documented approach of X Community Notes. The code here is our own.
- Manon Richard, Lisa Giordani, Cristian Brokate and Jean Liénard (VIGINUM), "Unmasking information manipulation:
  A quantitative approach to detecting Copy-pasta, Rewording, and Translation on Social Media", arXiv:2312.17338,
  2023, and its code D3lta (https://github.com/VIGINUM-FR/D3lta, MIT licence, copyright 2024 VIGINUM).
  `grouping/d3lta.py` rewrites its method (text cleaning, then copy-pasta, rewording and translation rules) with
  other embeddings and language detection; it does not copy D3lta's code.

## Software

Python, from `requirements.txt` (licences to be confirmed against the installed versions):

| Package | Use | Licence |
|---|---|---|
| fastapi | backend API | MIT |
| uvicorn | backend server | BSD-3-Clause |
| numpy | simulation and model | BSD-3-Clause |
| matplotlib | figures of `sim/sweep_n.py` (`sim/out/sweep/*.png`) only | Matplotlib licence (PSF-based, BSD-compatible) |
| scipy | FFT accountant, `sim/fft_walk.py` only | BSD-3-Clause |
| pytest | tests | MIT |
| jsonschema | contract tests | MIT |
| httpx | contract tests | BSD-3-Clause |

Python, from `grouping/requirements.txt` (the post matcher; the backend runs without them, on its stub):

| Package | Use | Licence |
|---|---|---|
| sentence-transformers | sentence embeddings | Apache-2.0 |
| torch, transformers | run the embedding model (installed by sentence-transformers) | BSD-3-Clause (torch, with the licences of its bundled parts), Apache-2.0 (transformers) |
| rapidfuzz | Levenshtein similarity | MIT |
| py3langid | language detection, with its bundled model (from langid.py by Marco Lui and Timothy Baldwin) | BSD-3-Clause |
| threadpoolctl | keeps numpy to one thread during language detection | BSD-3-Clause |

## Models

| Model | Author | Source | Licence | Use |
|---|---|---|---|---|
| paraphrase-multilingual-MiniLM-L12-v2 | sentence-transformers (Nils Reimers, Iryna Gurevych) | https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 | Apache-2.0 | embeddings of post texts in `grouping/`. Downloaded at first run, not in the repository |

JavaScript, from `web/package.json` (transitive packages are in `web/package-lock.json`):

| Package | Use | Licence |
|---|---|---|
| react, react-dom | interface | MIT |
| vite, @vitejs/plugin-react | build and dev server | MIT |
| tailwindcss, @tailwindcss/vite | styling | MIT |

Android, from `android/app/build.gradle.kts` (transitive packages are resolved by Gradle):

| Package | Use | Licence |
|---|---|---|
| ML Kit text recognition 16.0.1 (`com.google.mlkit:text-recognition`), with its bundled Latin model | reads the text of a post in a picture of the screen, on the phone | Google, ML Kit Terms of Service (not open source) |
| AndroidX: Compose UI, Material 3, Activity, Core, Lifecycle | interface | Apache-2.0 |
| Kotlin, kotlinx.coroutines, kotlinx.serialization | language, background work, JSON | Apache-2.0 |
| OkHttp, MockWebServer (Square) | HTTP client; fake server in tests | Apache-2.0 |
| Android Gradle Plugin, Gradle wrapper | build | Apache-2.0 |
| JUnit 4 | tests | EPL-1.0 |

## Text

All posts, notes, accounts, parties and outlets in `seed/content.py` are fictional and were drafted by a
language model. The interface labels them as machine-written.

## AI assistance

Parts of the code and documentation were written with an AI coding assistant.

Design work used Impeccable (Paul Bakaus, https://impeccable.style, Apache-2.0), a design skill for coding
agents. Its files are not part of this repository.

## Photos and images

No third-party photo or image yet. For each file: path, author, source URL, licence.

| File | Author | Source | Licence |
|---|---|---|---|
| `extension/icons/*` | the team | copies of our own brand kit in `brand/` (symbol and app icon) | ours |
| `brand/*` | the team | our own logo, symbol, favicons and colour tokens. The wordmark is outlined from Space Grotesk Bold (see Fonts) | ours |
| `extension/demo-posts/p17.png` | the team | picture of our own seeded post `p17` (text from `seed/content.py`), used for the demo accounts' post | ours |
| `extension/demo-posts/*.jpg`, `*.mp4`, `POSTS.md` | the team | our own seeded posts, exported by `scripts/export_demo_posts.py` from the drawings of `seed/images.py`; invented, machine-written content for our own demo accounts. The emoji in them are drawn with the exporting machine's system emoji font (Segoe UI Emoji on Windows) | ours, except the emoji glyphs: Microsoft, used as rendered text |
| `extension/data/sources/*.pdf` | the team | written by our own code in `seed/sources.py`; an invented document of an invented institution | ours |
| `web/public/posts/*.svg`, `web/public/reels/*.svg` | the team | drawn by our own code in `seed/images.py` (written with an AI coding assistant) from shapes, SVG filters, system fonts and the viewer's own emoji font; nothing downloaded, no generated or third-party image. The "reels" are animated SVG, not video | ours |
| `backend/v1/static/posts/*.svg`, `backend/v1/static/reels/*.svg` | the team | copies of the drawings above for the noted posts, placed next to the website's pages by `seed/seed.py` | ours |
| `backend/v1/static/pictures/*.svg` | the team | drawn by our own code in `backend/standin/pictures.py` (written with an AI coding assistant) from shapes, gradients and SVG filters: one drawing for each built-in story that is about a picture or a video. They stand for the picture the invented story describes; nothing downloaded, no photograph, no image-model output | ours |
| `public/pitch/media/polytechnique-logo.png` | École polytechnique | the school's logo, on the team slide of the pitch deck, to show where the team studies | École polytechnique; not covered by this repository's licence |
| `public/pitch/` (slides, other media), `demo.mp4`, `assets/demo.gif` | the team | the final pitch deck, its screen recordings of our own app and website, and the pitch video; `assets/demo.gif` is a 23-second cut of the video (the post, the notes beside it, the agreement rule, the logo) | ours |

## Fonts

Named in `brand/`; no font file is in the repository.

| Font | Author | Source | Licence |
|---|---|---|---|
| Space Grotesk | Florian Karsten | https://fonts.google.com/specimen/Space+Grotesk | SIL OFL 1.1 |
| Inter | Rasmus Andersson | https://fonts.google.com/specimen/Inter | SIL OFL 1.1 |

## Datasets

For each dataset: name, provider, URL, licence, what we use it for.

| Dataset | Provider | URL | Licence | Use |
|---|---|---|---|---|
| D3lta synthetic dataset (`notebooks/synthetic_dataset_documents.csv`, `synthetic_dataset_pairs_unbalanced.csv`) | VIGINUM | https://github.com/VIGINUM-FR/D3lta | MIT | Checks that `grouping/d3lta.py` matches the D3lta library (`grouping/eval.py --synthetic`). Not in the repository; aggregate results are in `grouping/README.md` |
| Polis openData: `vtaiwan.uberx` and `american-assembly.bowling-green` (`participants-votes.csv`) | The Computational Democracy Project | https://github.com/compdemocracy/openData | CC BY 4.0 | Real vote matrices for the privacy experiment (`sim/polis_experiment.py`). Agree / disagree votes on opinion statements, used as an analogue of note ratings. The raw files are downloaded by `sim/polis.py` and are not in the repository; only aggregate results (`sim/results/polis.json`) are. Not used in the clickable demo. |

User counts used in the adoption scenarios (`sim/scenarios.py`); figures only, no data downloaded:

| Figure | Source | URL |
|---|---|---|
| Instagram, 3 billion monthly active users worldwide (September 2025) | Meta announcement, as reported by TechCrunch | https://techcrunch.com/2025/09/24/instagram-now-has-3-billion-monthly-active-users-will-test-features-to-help-users-control-their-feeds |
| Instagram, 28.2 million monthly active users in France (January 2026) | We Are Social / Meltwater, as reported by Blog du Modérateur | https://www.blogdumoderateur.com/chiffres-instagram/ |

## Brands

No logo or original graphic of a real platform is in this repository. Instagram and Facebook are trademarks of
Meta Platforms, Inc. Their names appear in the pitch and in `extension/` (the addresses the extension runs on,
and the line "added by your extension, not by Instagram"). Concorde is not affiliated with or endorsed by Meta.

## Demo video

`demo.mp4` (the same file as `public/pitch/media/concorde-pitch-video.mp4`) is the team's pitch video. It builds on a
HyperFrames composition (HTML, CSS and one GSAP timeline) whose source stays in the team's working repository and is
not part of this one; the paths below are that composition's.

| Element | Source | Licence |
|---|---|---|
| HyperFrames CLI (`hyperframes@0.9.106`, run through `npx`, not vendored) | HeyGen, https://github.com/heygen-com/hyperframes | to be confirmed against the published package |
| GSAP 3.15.0 (loaded from jsDelivr at render time) | GreenSock, https://gsap.com | GSAP standard licence (free for this use) |
| `video/concorde-demo/kit/` (Motion Kit: `motion-kit.js`, `motion-kit.css`, `audio/make_sfx.py`) | written by the team with an AI coding assistant; also proposed to https://github.com/Prakhar-Tiwari-1/Product-to-Video (pull request 1) | ours |
| `video/concorde-demo/assets/soundtrack.mp3`, `video/concorde-demo/sfx/*.mp3` | synthesised by `kit/audio/make_sfx.py` (numpy); nothing downloaded | ours |
| `video/concorde-demo/vo/*.mp3` | machine voice: Kokoro-82M (voice `bm_george`) through `hyperframes tts`, run locally. A placeholder until a team member records the narration | Kokoro-82M is Apache-2.0 (to be confirmed) |
| `video/concorde-demo/assets/concorde-*.svg` | copies of our own brand kit in `brand/` | ours |
| Caveat typeface (handwriting; loaded from Google Fonts at render time, not vendored) | The Caveat Project Authors, https://fonts.google.com/specimen/Caveat | SIL Open Font License 1.1 |
| Drawings in the video (pastries, people, book, robot, phones, server, gavel) | SVG paths written by the team with an AI coding assistant, inside `video/concorde-demo/index.html` | ours |
| Screenshots of Instagram and Facebook with the Concorde extension | captured by the team from its own private demo accounts; they appear in the rendered video only. The image files (`video/concorde-demo/capture/`) are kept out of the repository | the platforms' interfaces belong to Meta; shown to illustrate how the extension works there |
| Screenshots of the Concorde web prototype (Stories, Watchlist, Events pages) | captured by the team from its own running prototype (`backend/`), on the simulated dataset in `data/`; the events shown are examples. The image files (`video/concorde-demo/capture/`) are kept out of the repository | ours |

The narration text was written by the team and edited with a language model. The post, the
note and the account name in the video are invented. The video labels the note as simulated and the voice as
machine-made.

## Built-in dataset (`backend/standin/`)

The stories, posts and notes in `backend/standin/content.json` and `content_more.json` are invented and were written by a language model on 3 December 2026 for this prototype. No real post, person, party or media outlet is used; outlet and brand names are made up, and any resemblance to a real one is unintended. The report counts and most ratings are generated by `backend/standin/build.py` and the server, not collected from people. The account names shown next to a story's post on the website ("@lea_m_4821 on Instagram") are invented too: `build.py` makes them up from a list of first names and random digits, and the names of the seeded posts come from `seed/content.py`. None is the account of a real person, and any match with an existing account is unintended. The official-information cards link to the public homepages of elections.interieur.gouv.fr, cybermalveillance.gouv.fr, vigicrues.gouv.fr and service-public.fr.

## Events on the website (`backend/standin/events.json`)

The events are invented, with one exception: the Disinformation and Democratic Sovereignty Hackathon of 2 to 4 December 2026 (organised by Artefact at the Adopt AI summit) is real.

Six upcoming "Concorde Talks" (9 December 2026 to 3 February 2027) are billed to Arcom, the CNIL, VIGINUM and Artefact, at organisation level, with no individual named. **These talks do not exist. None of the four organisations has agreed to give one, has been asked, or is a partner, funder or member of Concorde.** Their names are used by a team decision of 3 December 2026 to show what the events page of a running network could look like. Past talks on the page are attributed to invented speakers. The web pages carry no such notice, so it has to be said when the page is shown.

## Circles and website copy (`backend/standin/circles.json`, `backend/standin/site.json`)

Machine-written, and invented. Concorde is a hackathon prototype: it has no circles, no members, no council, no partner readers and no release history. In particular:

- the 14 circles, their member counts, venues, meeting times and hosts (`circles.json`), and the totals the home page derives from them;
- the list of "partner readers" (newsrooms, fact-checking desks, associations, research groups): every name is invented and stands for no real organisation;
- the milestones, the changelog and the weekly Watchlist brief;
- the governance, roles and charter text, which describes the project's design document as if it were running.

The "Where the cards point" list names real French public services and links to their public sites. Concorde is not affiliated with any of them. The pages `/about`, `/charter`, `/circles` and `/faq` carry no such notice, so it has to be said when they are shown.
