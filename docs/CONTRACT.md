# Concorde contract

The agreement between the Android app, the backend, `privacy/` and `grouping/`. Copied from the team's build plan, section 3, on 3 December 2026; from now on this file is the reference.

**Changing it:** message all four first, then Madhav edits this file. Never a silent change. Changes are logged at the bottom.


## 1. HTTP API (JSON)

Base URL is configurable in the app. Every request carries `X-Concorde-Token`, a random id from `/v1/join`. It stands in for the anonymous tokens of the real design and identifies nobody.

| Call | Request | Response |
|---|---|---|
| `POST /v1/join` | `{}` | `{"token": "…"}` |
| `POST /v1/resolve` | `{"text": str or null, "url": str or null, "platform": str or null, "report": true}` | `{"story": Story or null, "match": {"method": "link" / "text" / "none", "score": float}, "cards": [Card]}` |
| `POST /v1/stories` | `{"claim": str, "url": str or null, "platform": str or null}` | `{"story": Story, "created": bool, "cards": [Card]}` |
| `GET /v1/queue?n=5` | | `{"notes": [QueueItem]}`: notes the server drew for this token |
| `POST /v1/ballots` | `{"note_id": str, "requested": bool, "contribution": object}` | `{"accepted": true}` |
| `GET /v1/notes/{id}` | | `{"status": …, "released": Tally or null}` |
| `GET /v1/table` | | `[{"note_id", "post_text", "note_text", "polarity": -2..2, "intercept": float}]`: the public table the phone fits its profile against |
| `GET /v1/stories?view=public` or `partners` | | `[Story]` |

`contribution` is opaque to the backend. Its shape is defined by Aron in `privacy/PROTOCOL.md`. The backend stores no vote; it hands the object to the engine.

```jsonc
// Story
{"id": "s03", "title": "…", "claim": "…", "status": "noted" | "under_review" | "no_note" | "no_agreement",
 "first_seen": "2026-12-01T09:12:00Z", "reports": 42,
 "signals": {"impersonation": false, "copy_paste": true, "voting": false, "burst": 3.4}}

// Card: the app renders the list in order
{"type": "note", "note_id": "n03", "text": "…", "sources": [{"title": "…", "url": "…"}],
 "badge": "cross_side" | "soiree" | "early", "meta": "rated by 27 people at the Soirée zéro; leanings not measured"}
{"type": "under_review", "count": 3}
{"type": "factcheck", "publisher": "AFP Factuel", "headline": "…", "url": "…", "verdict": "Faux"}
{"type": "official", "service": "…", "headline": "…", "url": "…"}
{"type": "none"}        // show "No context yet. What does it claim?"

// QueueItem
{"note_id": "n03", "story_title": "…", "post_text": "…", "note_text": "…", "sources": [...], "requested": true}

// Tally, released once when a note closes
{"cells": {"A_yes": 31, "A_no": 4, "B_yes": 22, "B_no": 6, "N_yes": 9, "N_no": 1}, "epsilon": 2.6, "n": 73}
```

Ballot cells, in this order everywhere: `["A_yes", "A_no", "B_yes", "B_no", "N_yes", "N_no"]`. `N` is a rater with no profile. The prototype has two buttons, helpful and not helpful.

## 2. Python interfaces

```python
# grouping/api.py  (Sarah)
class Grouper:
    def __init__(self, stories: list[dict], posts: list[dict]): ...
    def assign(self, text: str) -> dict:
        """{"story_id": str | None, "score": float, "borderline": bool}"""
    def add_story(self, story_id: str, text: str) -> None: ...
    def add_post(self, story_id: str, text: str) -> None: ...
    def signals(self, story_id: str) -> dict:
        """{"n_posts": int, "n_near_copies": int, "copy_paste": bool}"""

# privacy/api.py  (Aron)
CELLS = ["A_yes", "A_no", "B_yes", "B_no", "N_yes", "N_no"]
def encode(side: str | None, helpful: bool) -> dict:
    """Reference for what leaves a phone. Prakhar ports this to Kotlin."""
class Engine:
    def submit(self, note_id: str, contribution: dict) -> None: ...
    def close(self, note_id: str) -> dict: ...          # a Tally
    def tally(self, note_id: str) -> dict | None: ...   # None until closed
    def log(self, n: int = 50) -> list[str]: ...        # what an observer sees, for the /privacy page
def decide(cells: dict, panel_size: int) -> str:
    """"agreed" | "no_agreement" | "open". One config: quorum 60%, each side >= 60% helpful, gap >= 40 points."""
def fit_profile(ratings: list[tuple[str, bool]], table: list[dict]) -> dict:
    """{"leniency": float, "lean": float, "side": "A" | "B"}"""
```

## 3. Data files

```jsonc
// data/stories.json
[{"id": "s01", "title": "…", "claim": "…", "first_seen": "…",
  "signals_manual": {"impersonation": false, "voting": false},
  "factcheck": {"publisher": "…", "headline": "…", "url": "…", "verdict": "…"} or null,
  "official":  {"service": "…", "headline": "…", "url": "…"} or null}]

// data/posts.jsonl   one per line; story_id null = distractor
{"id": "p001", "story_id": "s01", "platform": "x", "url": "…", "text": "…", "ts": "…", "lang": "fr"}

// data/notes.json
[{"id": "n01", "story_id": "s01", "text": "…", "sources": [{"title": "…", "url": "…"}], "author": "team"}]

// data/table.json   calibration items served by /v1/table (a toy, hand-set)
[{"note_id": "c01", "post_text": "…", "note_text": "…", "polarity": -2, "intercept": 0.3}]
```

## 4. Fixtures and the mock server

`backend/fixtures/` holds one example JSON per response above. The mock server (`scripts/run.sh --mock`) serves them at the real paths, so the app can be built before the real server answers. All fixture content is invented placeholder text, marked "FIXTURE".

| Call | Fixture |
|---|---|
| `POST /v1/join` | `join.json` |
| `POST /v1/resolve` | `resolve_note.json`, `resolve_under_review.json` or `resolve_none.json` (see below) |
| `POST /v1/stories` | `stories_create.json` |
| `GET /v1/queue` | `queue.json` |
| `POST /v1/ballots` | `ballots.json` |
| `GET /v1/notes/{id}` | `note_released.json` for `n01`, `note_open.json` for any other id |
| `GET /v1/table` | `table.json` |
| `GET /v1/stories?view=public` | `stories_public.json` |
| `GET /v1/stories?view=partners` | `stories_partners.json` |

How the mock chooses a `/v1/resolve` answer, so every card state can be reached from the phone:

- the `url` or `text` contains `review` → `resolve_under_review.json`
- the `url` or `text` contains `unknown` or `new`, or both are empty → `resolve_none.json`
- anything else → `resolve_note.json` (note, fact-check and official cards together)

## 5. Details the plan left open (decided by Madhav, say if you disagree)

- **Token.** `X-Concorde-Token` is required on every call except `POST /v1/join`. A missing token gives `401 {"detail": "missing token"}`. The mock server does not check it.
- **Errors.** FastAPI's default shape: `{"detail": "..."}` with a 4xx status. Unknown note id: 404.
- **`contribution` in fixtures** is `{"fixture": true}`. Its real shape comes from `privacy/PROTOCOL.md`.
- **Note status** in `GET /v1/notes/{id}` is `"open"`, `"agreed"` or `"no_agreement"`, the three values `decide` returns.
- **Story status follows from its notes:** a note `agreed` → `noted`; notes still `open` → `under_review`; all notes `no_agreement` → `no_agreement`; no notes → `no_note`.
- **Port.** The new server listens on 8100. The earlier prototype's API keeps 8000.

## 6. Additions since the plan (additive: nothing above changed)

The real server (`backend/v1/main.py`, started by `scripts/run.sh`) answers everything above, plus:

| Call | Request | Response |
|---|---|---|
| `GET /v1/feed?scope=all` / `france` / `world`, `&n=10` | | `[{"story": Story, "scope": "france" or "world", "pick": "trending" or "random", "notes": [{"note_id", "text", "sources", "status", "rated": bool}], "cards": [Card]}]`: about 70% most-reported stories, 30% drawn at random from the rest. For the website's scroll |
| `GET /v1/stories/{id}?view=partners` / `public` | | `{"story": Story, "scope", "notes": [{"note_id", "text", "sources", "status", "ballots", "simulated", "released": Tally or null}], "cards": [Card], "timeline": [{"start", "reports"}], "platforms": {"x": 5, ...}, "posts": {"n_posts", "n_near_copies"}, "post_urls": [str]}`. `timeline` is 28 six-hour windows ending now. `post_urls` is filled only for `view=partners` and only when the story has an impersonation or copy-paste signal |
| `GET /v1/stories?view=rising` | | `[Story]`: stories without an agreed or open note, listed only once they are 48 hours old (env `CONCORDE_RISING_DELAY_H`). `view=public` and `view=partners` are unchanged |
| `GET /v1/alerts` | | `[{"story": Story, "level": "high" or "elevated", "reports_24h", "reports_6h", "age_hours", "per_hour", "reasons": [str]}]`, most urgent first. The Watchlist's high-risk rule: a story first seen at most 72 hours ago with 150 or more reports in the last 24 hours is `elevated`; 500 or more, or a voting-procedure or impersonation signal, makes it `high` |
| `GET /v1/notifications?since=<id>` | | `{"latest": id, "notifications": [{"id", "at", "kind", "title", "body", "story_id", "note_id"}]}`. `kind` is `spreading` (a story became high risk; sent once per story, to everyone), `rating_needed` (a note was proposed; to everyone), `decided` (a note this token rated was closed; to that token only) or `message` (sent from the demo controls). Poll with `since=<latest>`; without `since` it returns the five most recent. The server does not push: the app polls and raises the phone notification itself |
| `GET /v1/stats` | | totals: `stories`, `posts`, `reports`, `reports_24h`, `reporters`, `notes`, `notes_agreed`, `notes_no_agreement`, `notes_open`, `ratings`, `circles`, `members` (the last two counted from `circles.json`). No token needed |
| `POST /v1/notes` | `{"story_id", "text", "sources": [{"title", "url"}]}` | `{"note_id", "status": "open", "story": Story}`: a visitor proposes a note; it enters the rating queue. 400 unless the text has 20 to 500 characters and at least one source has a link; 404 unknown story |
| `GET /v1/noted-posts` | | `[{"url", "story_id", "cards": [Card], "notes": [{"note_id", "text", "sources", "author", "status", "ballots", "released": Tally or null, "extra": object}]}]`: every known post link whose story has a card to show or a note of any status. `notes` lists every note of the story, shown or not; `extra` holds the note's optional dataset fields (see below). For the browser extension: download once, match links locally, so no request says which post is being read. No token needed |
| `GET /v1/events` | | `[{"id", "title", "circle", "city", "place", "starts", "kind", "description", "example": bool}]`. No token needed |
| `GET /v1/circles`, `GET /v1/site` | | editorial content for the website, served as stored in `circles.json` (a list) and `site.json` (an object), read from disk on each request. No token needed |
| `GET /v1/privacy-log?n=50` | | `{"engine": str, "lines": [str]}`: `Engine.log`, for the `/privacy` page. No token needed |
| `GET /v1/health` | | which grouper, engine and data files are in use, the panel size, and `rule`: `{"quorum": 0.6, "side_helpful": 0.6, "gap": 0.4}` (the thresholds of the stub rule; `null` once another `decide` is in use). No token needed |
| `POST /v1/admin/simulate` | `{"note_id", "n": 100, "share_a": 0.5, "yes_a": 0.8, "yes_b": 0.8, "close": true}` | adds simulated raters to an open note; they are counted apart and named on the card |
| `POST /v1/admin/surge` | `{"story_id", "n": 1000, "hours": 2}` | adds reports to a story over the last hours, as if it were suddenly shared widely; past the threshold it becomes high risk and everyone gets a `spreading` notification |
| `POST /v1/admin/notify` | `{"title", "body", "story_id"}` | sends a `message` notification to everyone |
| `POST /v1/admin/panel?size=5` | | sets how many ratings close a note (also env `CONCORDE_PANEL`) |
| `POST /v1/admin/close/{note_id}` | | closes a note now |
| `POST /v1/admin/reset` | | reloads the seed, forgets every report and rating |

The `admin` calls have no login. They exist for the laptop running the demo, and answer 403 through the public tunnel address.

**Any origin may call the API** (CORS is open), so the browser extension, the web app on another port and pages on other machines can all use it.

Behaviour worth knowing:

- **A story may carry an optional `"scope": "france"` or `"world"` in `data/stories.json`** (default `france`). It is not part of the Story shape the app receives; only `/v1/feed` returns it.
- **`POST /v1/ballots` errors:** 404 unknown note, 409 note closed or already rated by this token, 400 contribution refused by the engine.
- **A note closes** when its number of ratings reaches the panel size, or through an admin call. After closing its status is `agreed` or `no_agreement`.
- **`released.epsilon` is `null`** while the stub engine is in use (it adds no noise, so there is nothing to report). App code should accept null.
- **`/v1/resolve` with a link inside `text`** (as Android delivers it) works: the server pulls the first URL out and cleans it.
- **`POST /v1/stories` with a `url`** remembers the link, so the next share of it resolves to that story.
- **Card badge:** `cross_side` when both sides are present in the tally, otherwise `soiree`. `meta` gives the number of ratings ("rated by 144 people"). Raters added by the dataset or the demo controls are included in that number; `GET /v1/stories/{id}` still reports them apart, as `simulated` on each note.
- **Stub contribution** (until `privacy/PROTOCOL.md` exists): `{"protocol": "stub-onehot", "v": [0,0,0,0,1,0]}`, a one-hot vector over the cells. It is not private and is labelled so on `/privacy`.
- **Short links** from `t.co`, `vm.tiktok.com`, `vt.tiktok.com`, `youtu.be`, `fb.me`, `fb.watch` and `redd.it` are followed by the server before matching; any failure leaves the link as it is.
- **Storage:** stories, posts, notes and reports are in a SQLite file, `backend/v1/concorde.db` (env `CONCORDE_DB`), seeded when empty and kept across restarts. Ratings of notes that were still open are lost on a restart, because the engine holds them in memory; closed notes keep their tally.
- **Seeded times.** Every seeded post counts as one report at the post's `ts`. At load, all seeded times are moved together so that the newest post is 20 minutes old (env `CONCORDE_SHIFT=0` turns this off), so `first_seen`, the timeline and `burst` look live whenever the demo runs.
- **Report volumes.** An optional `reports.json` next to `stories.json` lists `{"story_id", "ts" (an hour), "platform", "n"}`; at load each becomes `n` reports inside that hour.
- **Pre-rated notes.** A note in `notes.json` may carry `"simulate": {"n": 120, "yes_a": 0.86, "yes_b": 0.8}`: at load, that many simulated raters rate it through the engine and it closes. They are counted apart, as with `/v1/admin/simulate`.
- **`CONCORDE_DATA`** points the server at another dataset folder in place of `data/`.
- **The layer's posts (`data/layer/`).** When the dataset folder has a `layer/` folder, its `stories.json`, `posts.jsonl` and `notes.json` are added to the dataset in use (the stand-ins or `data/`). `seed/seed.py` writes it: one story per noted post of the seeded world (story id = the seed's post id, for example `p17`), the post's addresses (the fictional Pictora one, and the real Instagram and Facebook addresses of our own demo accounts from `extension/bindings.js`) and its notes (ids `seed-n12`). With it the website, the phone app and the extension show the same notes. `GET /v1/health` lists the files under `data`. After running the seed again, `POST /v1/admin/reset` loads the new files.
- **A note may carry optional fields in `notes.json`** (anything besides `id`, `story_id`, `text`, `sources`, `author`, `simulate`). The server keeps them and returns them as `extra` in `GET /v1/noted-posts`. The seeded notes carry the bridging model's `i_n` and `f_n`, `camp_helpful_share`, `created_at`, `reason`, and `sources_full` (the sources including documents with no link).
- **Two decision rules.** A note that carries the model's numbers `i_n` and `f_n` is decided by the model's publication rule (`i_n >= 0.40` and `abs(f_n) < 0.5`; `model_rule` in `GET /v1/health`), whatever its ballot cells say. Every other note is decided by `decide` on its cells, as before. Only dataset notes can carry model numbers; a note proposed through `POST /v1/notes` never does.
- **Links inside the site.** A source or fact-check `url` stored as `/path` is sent out with the address the client used (for example `https://<tunnel>/source?story=s01&note=n01&i=1`), so an app can open it in a browser. The built-in dataset's sources and fact-checks all point at `/source`, a page that shows the reference and the note and story that cite it.
- **Data files:** the server reads `data/stories.json`, `data/posts.jsonl`, `data/notes.json`, `data/table.json`, `data/events.json` when they exist, and otherwise the built-in dataset of the same name in `backend/standin/` (50 invented stories).

## Change log

- 4 December 2026: `/v1/feed` opens with up to two stories that have an agreed note (fewest emoji first, then most reported); each item carries `"lead": true` or `false`, and each note in it carries `released` (the tally once closed, else null) and `model` (`{"i_n", "f_n"}` or null). `POST /v1/resolve` and `POST /v1/stories` also return `similar`: up to 3 other stories with a shown note, as `[{"story", "score", "match", "cards"}]`; `match` null means only close, and the app asks before showing it (Prakhar). The default panel size is 1,000. Added on the laptop only: `POST /v1/admin/post/{note_id}` (show a note now; its card says the team posted it), `POST /v1/admin/invites?n=5` (single-use invitation codes, shown once), `POST /v1/admin/members-only?on=true`; `/v1/join` answers `member`, and `/v1/health` answers `members_only` and `model_rule`. See `docs/ACCOUNTS_AND_SPAM.md`.
- 3 December 2026, extension link (Aron): `GET /v1/noted-posts` now also returns `notes` for each entry, and lists a story that has notes but no card. `data/layer/`, optional note fields (`extra`) and the model's rule for notes that carry `i_n` and `f_n` added to section 6; `GET /v1/health` gained `model_rule`. Changed for existing callers: one more key in each `/v1/noted-posts` entry, and more entries. The notes table gained a column, so an older `concorde.db` is rebuilt from the seed at the next start.
- 3 December 2026: copied from the plan; sections 4 and 5 added.
- 3 December 2026, late night: `GET /v1/circles`, `GET /v1/site`; `/v1/feed` items and `/v1/stories/{id}` carry `extra` (optional editorial fields of a story: `category`, `region`, `summary`); any `backend/v1/static/<page>.html` is served at `/<page>`.
- 3 December 2026, late night: `GET /v1/alerts`, `GET /v1/notifications`, `GET /v1/stats`, `POST /v1/admin/surge`, `POST /v1/admin/notify` and `reports.json` added. Changed: the note card's `meta` no longer names simulated raters, and the badge `early` is no longer used.
- 3 December 2026, night: `GET /v1/stories/{id}`, `view=rising`, seeded times, pre-rated notes and `CONCORDE_DATA` added to section 6. No existing answer changed shape.
- 3 December 2026, evening: `GET /v1/noted-posts`, open CORS, and the admin lock on the public address added.
- 3 December 2026, evening: `POST /v1/notes`, short links and SQLite file storage added to section 6.
- 3 December 2026, later: section 6 added with the real server (feed, events, demo controls). Nothing in sections 1 to 3 changed.
