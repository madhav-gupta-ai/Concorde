# Concorde browser extension (demo)

Shows Concorde notes on real Instagram and Facebook pages in Chrome or Edge. No build step, no dependencies.

## What is real and what is not

- Real: an installed extension that finds posts on instagram.com and facebook.com and puts a Concorde panel under them. Matching happens in the browser, against a list of noted posts.
- Where the list comes from: the Concorde server (`backend/v1`, `http://localhost:8100` unless the popup says otherwise). The extension downloads the whole list with one request, `GET /v1/noted-posts`, when the browser starts and about every 20 seconds while an Instagram or Facebook tab is open. The request is the same for everyone and names no post, so the server does not learn which post is read; it carries no token and no cookie. This is the only request the extension makes. In the demo it is plain HTTP to the laptop's own server.
- With no server: the list that ships with the extension (`data/noted-posts.js`) is used, so the demo also runs offline. If the server stops answering, the last downloaded list stays. The popup says which one is in use.
- Simulated: the notes, scores and ratings. They come from the seeded world, the same data as the Pictora demo. `seed/seed.py` writes that world both into `data/noted-posts.js` and into the server's dataset (`data/layer/`), so the two lists agree.
- Demo wiring: a real post gets its notes through a **binding** that says "this post stands for seeded post `p17`". A binding comes from `bindings.js`, from the popup, or from the server's list when it holds the post's real address (the seed copies the addresses of `bindings.js` there). A real deployment would have notes written on the post itself and no bindings.
- A story of the server that is not from the seed (the server's own dataset, or a note agreed by live raters) can be bound in the popup too. Its notes have no model numbers, so they show "agreed" or "new" in place of a score.
- Two rules decide what is shown. A seeded note follows the bridging model's publication rule, also on the server. A note rated live on the server follows the server's rule on ballot counts (`docs/CONTRACT.md`).
- The score next to each note (0 to 100, with a bar) is a display of the model's two public numbers, not a new model. 50 is the publication threshold (`i_n` = 0.40), 100 is `i_n` = 0.60, and a one-sided note (`abs(f_n)` at least 0.5) stays under 50, so "50 or more" is exactly the publication rule. A note with fewer than 20 ratings gets "new" in place of a number. The mapping is in `score()` in `src/content.js`.
- What is open under a post: at most 10 notes that pass the publication rule, best score first. "Show more" opens a fixed-size sample (3) of the other notes, so they can be rated. The sample looks random but is fixed, so every run shows the same notes. The panel has no "why is this note shown" view; the Pictora demo has it.
- The panel itself carries no "demo", "simulated" or "machine-written" label (a team choice on 3 December, a deviation from the team's default that machine-drafted text is labelled). The slides and this README are where that is said, so say it in the pitch.
- Each note shows its writer's alias and date, and under "Show more" its sources: links open, PDFs and photos can be viewed or downloaded. Sources are optional. The seeded notes cite invented web addresses, which do not open, and one PDF that does (`data/sources/register-audit-2026.pdf`, written by `seed/sources.py`, an invented document).
- A note written in the panel can carry links (in the text) and attached photos or PDFs (3 MB each at most). Nothing is uploaded: the files are kept in the browser's extension storage with the note.
- The panel does not show the credibility signal of the post's linked source (mechanism 3): the Instagram post carries no link for it to refer to. The Pictora demo shows it. The signals are still in `data/noted-posts.js`.
- A note writer's alias is a button: it opens that writer's page inside the panel, with the number of notes written, how many score 50 or above, the date of the first one, and the notes themselves. All of it is counted from `data/noted-posts.js`; the seed spreads the notes over six invented aliases.
- The "i" next to the name explains the score in two sentences.
- Ratings and notes written in the panel are kept in the browser's extension storage. They are sent nowhere and change no score: the extension reads from the server and writes nothing to it.
- Barely tested on the live sites. On 3 December the structure of our live Facebook demo profile was read (posts sit in an `aria-posinset` element; the date links to `/permalink.php?story_fbid=pfbid…` only after a focus event) and the script was adjusted to it, but the panel itself was not seen running there. The rest was tested on `test/mock.html`, which copies the structures the script relies on. Both sites change their markup often, so try it with the demo account before the pitch and record a video as the fallback.

## Install

1. Open `chrome://extensions`, switch on "Developer mode".
2. "Load unpacked", choose this `extension/` folder.
3. After editing a file here, press the reload arrow on the extension's card and reload the tab.

## Set up the demo posts

1. With our own demo account, publish a post that carries the invented text of a seeded post (`seed/content.py`; the ids with notes are in `data/noted-posts.js`). The seed's images are SVG: `python scripts/export_demo_posts.py` turns them into a JPEG per picture and an MP4 per reel in `demo-posts/`, and writes `demo-posts/POSTS.md` with each post's caption and the note it will get (needs Chrome or Edge, and ffmpeg).
2. Open the post's own page (the address contains `/p/…`, `/reel/…` or `/posts/…`).
3. Click the Concorde icon, pick the seeded post in the list. The panel appears at once.
4. To share bindings with the team, copy the line the popup shows under "Bindings" into `bindings.js`.

Rules for the demo posts:

- Only posts of our own demo accounts. Never bind a real person's post: a note under it would be an invented claim about a real person.
- The seeded posts include invented election rumours. Keep the demo accounts private, or say in the caption that the post is fictional demo content, so it does not circulate as a real claim.

## Where the panel appears

- In an Instagram feed: under the post, inside the post's own element.
- In a Facebook feed (home, a profile, a page): one panel docked in the bottom-right corner. It shows the notes of the bound post in view and moves to the next bound post as the page scrolls; the post it is about gets a thin outline. While no bound post is in view there is no panel.
- To bind a post from a Facebook feed, scroll it into view and open the popup: "This post" is then the post in view. Facebook leaves a placeholder in a post's own link until the link gets focus or the pointer; the script sends each such post a focus event so that the page fills the link in. A photo post is also found through its photo address (`facebook:<fbid>`).
- On a post's own page: docked in the bottom-right corner, because that layout puts the photo and the comments side by side.
- The docked panel can be moved by its header and resized by any edge or corner of its frame; minimised, the icon can be dragged too. Place and size are kept in the browser's extension storage.
- Facebook gives one post several addresses with different ids. Each gives a different key, so bind each address the demo opens.

## Try it without an account

From the repo root: `python -m http.server 5180 --directory extension`, then open
`http://localhost:5180/test/mock.html`. Add `?page=https://www.instagram.com/p/MOCKdock/` to see the docked panel, and
`?server=http://localhost:8100` to draw from a running server's list in place of the shipped one.

## Files

| File | What |
|---|---|
| `manifest.json` | Manifest V3. Permissions: `storage` (on/off, bindings, own ratings and notes, the downloaded list), `activeTab` (the popup reads the open tab's address) and the demo server's address, `localhost:8100`. |
| `data/noted-posts.js` | Generated by `seed/seed.py`. Per post: id, URL, link signals, notes. No post text, author or image. |
| `data/sources/` | Documents that notes cite, generated by `seed/sources.py`. |
| `bindings.js` | Bindings shared through the repo. Edited by hand. |
| `src/urls.js` | Post address to key, e.g. `instagram:DAbc123`. |
| `src/background.js` | Downloads the server's list into the browser's storage. The only code that makes a request. |
| `src/server.js` | Puts the downloaded list and the shipped one together. |
| `src/content.js` | Finds posts, draws the panel (shadow DOM, so the page's styles and ours do not mix). |
| `src/popup.html`, `src/popup.js` | On/off switch, the server's address and download status, and the binding setup. |
| `test/mock.html` | Stand-in host page. |
