# grouping/

Owner: Sarah. Finds the posts that say the same thing as a new post, so that their community notes can be
shared. The method is D3lta's (VIGINUM), with MiniLM embeddings.

## What it does

Given a post's text, it returns the closest posts already stored, each with D3lta's verdict:

| Verdict | Rule |
|---|---|
| `copy-pasta` | same language, nearly the same characters: Levenshtein similarity above 0.70 on the cleaned text (links, mentions, emoji, accents, punctuation and edge hashtags removed) |
| `rewording` | same language, cosine similarity of the MiniLM embeddings of at least 0.80 |
| `translation` | different languages, cosine of at least 0.80 |
| `null` (close only) | cosine of at least 0.50, but none of the above. It may be about something else |

A post's notes are the notes of its story (`story_id` in the `notes` table). For the top 3, `similar.py` returns:

- each post with its score, its verdict and the ids of its story's notes;
- the notes reached through a D3lta match, each listed once, with the posts it came through.

Notes of close-only posts stay as ids, and the app should ask the user before showing them.

## Run it

```
pip install -r requirements.txt -r grouping/requirements.txt
python -m grouping.similar "Schools closed for three weeks according to the prefecture, please warn the parents"
python -m grouping.similar --post p068            # a post in the database, left out of its own results
python -m grouping.similar --json --matches-only "..."
python -m grouping.eval                           # the numbers below
python -m pytest grouping backend
```

- **Data.** `similar.py` reads the backend's database (`backend/v1/concorde.db`, env `CONCORDE_DB`). Before the backend has created it, `similar.py` reads the seed files the backend would load.
- **Model download.** The first run downloads the model, 460 MB, from Hugging Face. After that it works offline, so run it once with a network connection before the demo.
- **Smaller install.** On a machine without a GPU, `pip install torch --index-url https://download.pytorch.org/whl/cpu` first gives a much smaller install.

Example, on the stand-in data:

```
query: Schools closed for three weeks according to the prefecture, please warn the parents
1. p059  score 0.850  translation  story s07  notes ['n07', 'n08']
2. p061  score 0.816  translation  story s07  notes ['n07', 'n08']
3. p063  score 0.701  close only, not a D3lta match  story s07  notes ['n07', 'n08']
note n07 (story s07, status agreed, via p059, p061) ...
note n08 (story s07, status no_agreement, via p059, p061) ...
```

## In the backend

`backend/v1/main.py` imports `grouping.api.Grouper` when it can, and otherwise uses its stub. `/v1/health` says which one is in use. If the packages are missing, or the model was never downloaded and there is no network, the backend runs on the stub.

The contract (`docs/CONTRACT.md`, section 2) is unchanged:

- **`assign(text)`** returns the story of the closest post or story claim that D3lta matches.
  - It is borderline when that entry is only close: cosine from 0.70 to 0.80, and not a copy.
  - It returns no story below 0.70.
  - It adds a `match` key with the verdict, which the backend may ignore.
- **`signals(story_id)`**: `n_near_copies` counts the posts that have a copy-pasta of themselves in the story. `copy_paste` is set from 3 such posts, as in the stub.
- **`similar_posts(text, k=3)`** is new. It is not in the contract and the backend does not call it yet.

To decide with the team:

1. **Post ids for the Grouper.** `main.py` passes the Grouper `select story_id, text from posts`. With `select id, story_id, platform, url, text, ts from posts`, `similar_posts` can also return post ids and links. The Grouper accepts both.
2. **Showing similar posts in the app.** To show the top 3 similar posts and their notes in the app, the backend needs an answer for them, for example in `/v1/resolve`. That is a contract change.

## Results

### D3lta's synthetic set: does the reimplementation match the library?

The set has 2,985 texts in 10 languages, in groups of copies, rewordings and translations of one seed text: 12,547 true pairs. Scoring is strict: any predicted pair between two groups counts as a false match, out of all 4.45 million pairs. In `grouping/`, the language is detected (97% right), not given.

| | Precision | Recall | Copies found | Rewordings | Translations |
|---|---|---|---|---|---|
| D3lta library, its own embeddings (USE) | 100% | 80.0% | 98.4% | 83.7% | 60.2% |
| D3lta library, MiniLM, threshold 0.80 | 98.4% | 84.5% | 96.6% | 81.1% | 76.8% |
| `grouping/` (this code) | 98.4% | 85.3% | 99.0% | 81.5% | 76.5% |

- **Why copies are found more often.** `grouping/` looks for copies from cosine 0.70, as D3lta does from its lowest threshold.
- **Lower thresholds.** With the library and MiniLM, a threshold of 0.75 gave 91.5% precision and 91% recall, and 0.70 gave 77% and 95%.
- **To reproduce.** Run `python -m grouping.eval --synthetic DOCS PAIRS` with the two CSV files from D3lta's `notebooks/` folder.

### Stand-in posts (`backend/standin/`)

The stand-in set has 150 machine-written posts: 120 on 14 stories and 30 on none. Each post in turn is the query, left out of its own results.

- **D3lta matches in a top 3:** 103 results, all of them in the right story. 40 of the 120 story posts get at least one. The 30 posts on no story get none.
- **Close-only results:** 135 of 210 are in the right story (64%). The 24 shown for posts on no story are all wrong.
- **Closest post:** in the right story for 88 of 120 posts. The right story is somewhere in the top 3 for 95.
- **`assign`:** 46 of 120 story posts join their story (26 as copies, 16 as rewordings, 4 as translations) and none joins a wrong one. 19 are borderline, all on the right story, and 55 get no story. One post on no story is borderline, and none joins a story.
- **Signals:** 3 stories get the copy-paste signal.
- **Speed:** 9.5 ms per new text (embedding and search over 164 entries), on a 28-core CPU.

D3lta finds few matches in this set, and that is expected: the stand-in posts on one story were written to say different things. One post asks a question, another tells what a neighbour said. The median cosine between two posts of the same story is 0.48. D3lta is built for copies, rewordings and translations of one message, as coordinated campaigns spread them.

## Limits

- **Claims and their denials.** D3lta, like any embedding method, puts "X" and "not X" close together. Before a note is shown automatically, a contradiction check (NLI) is planned but not built.
- **Close-only results.** They are wrong for a third of the stand-in posts. Show their notes only after the user confirms. The Yes / Partly / No card needs a contract change and is not built.
- **No real French data.** There is no labelled set of real French post pairs, so all the numbers above come from synthetic or machine-written posts. The thresholds were chosen on D3lta's synthetic set.
- **Short texts.** A text under 20 characters once cleaned is never matched (a Chinese, Japanese or Korean character counts as two).
- **Embedding cache.**
  - Vectors of stored post texts are kept in `grouping/.cache/embeddings.npz` (gitignored), keyed by a hash of the text.
  - Delete the file to recompute them. `CONCORDE_EMBED_CACHE=""` turns the cache off.
  - The cache holds nothing about who shared a post.

## Files

| File | What |
|---|---|
| `d3lta.py` | the method: text cleaning, language, D3lta's rule, the embedder with its cache, the index |
| `api.py` | `Grouper` (contract) and `similar_posts` |
| `similar.py` | reads posts and notes from the database; top 3 with notes, from the command line |
| `eval.py` | the numbers above |
| `test_grouping.py` | D3lta's rules, and the Grouper on the backend's test data |

Environment variables:

- `CONCORDE_EMBEDDER`: another sentence-transformers model.
- `CONCORDE_EMBED_CACHE`: the cache file.
- `CONCORDE_DB` and `CONCORDE_DATA`: the same as for the backend.
