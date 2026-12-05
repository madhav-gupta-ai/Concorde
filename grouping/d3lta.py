"""D3lta's method for finding posts that say the same thing, with MiniLM embeddings.

D3lta (VIGINUM, MIT licence, https://github.com/VIGINUM-FR/D3lta) sorts near-duplicate texts into three types:

- copy-pasta: same language, nearly the same characters (Levenshtein similarity on the cleaned text)
- rewording: same language, close meaning (cosine similarity of sentence embeddings)
- translation: different languages, close meaning

This file reimplements its rules (`preprocess_text`, `prepare_dataset`, `compute_duplicate_types`) without
TensorFlow. Changes from D3lta: embeddings from paraphrase-multilingual-MiniLM-L12-v2 in place of the Universal
Sentence Encoder; language from py3langid in place of fastText; pairs are looked for from FLOOR, below both
thresholds, so copies are found down to it; an unknown language does not make a translation; a Chinese, Japanese
or Korean character counts as two for the minimum length. Thresholds and results: grouping/README.md.
"""
import hashlib
import os
import re
import unicodedata
from pathlib import Path

import numpy as np
import torch
from py3langid.langid import MODEL_FILE, LanguageIdentifier
from rapidfuzz.distance import Levenshtein
from sentence_transformers import SentenceTransformer
from threadpoolctl import ThreadpoolController

MODEL = os.environ.get("CONCORDE_EMBEDDER", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
CACHE = os.environ.get("CONCORDE_EMBED_CACHE", str(Path(__file__).parent / ".cache" / "embeddings.npz"))  # "" turns it off

GRAPHEME = 0.70  # Levenshtein similarity above which two texts in one language are a copy (D3lta notebook: 0.7)
SEMANTIC = 0.80  # cosine above which two texts in one language say the same thing
LANGUAGE = 0.80  # cosine above which two texts in different languages say the same thing
FLOOR = 0.70     # copies count from here (D3lta searches from its lowest threshold); for the Grouper, a text
                 # between FLOOR and SEMANTIC that is not a copy is borderline
MIN_CHARS = 20   # texts shorter than this, once cleaned, are never matched (D3lta: 30); see size()

URL = re.compile(r"https?://\S+|www\.\S+")
MENTION = re.compile(r"@\w+")
EDGE_TAGS = re.compile(r"^(#\S+\s*)+|(\s*#\S+)+$")  # hashtags at the start or end of a post, not inside it
SYMBOLS = {"So", "Sk", "Cf", "Co", "Cs"}  # emoji, modifiers, joiners
_load = getattr(LanguageIdentifier, "from_model_file", None) or LanguageIdentifier.from_pickled_model  # py3langid 0.4+, older
_lid = _load(MODEL_FILE)
_blas = ThreadpoolController()


def clean(text):
    """D3lta's three versions of a text: (for Levenshtein, for the embedder, for language detection)."""
    embed = MENTION.sub("", URL.sub("", text or "")).strip()
    lang = "".join(c for c in EDGE_TAGS.sub("", embed) if unicodedata.category(c) not in SYMBOLS)
    lang = re.sub(r"\s+", " ", lang).strip()
    grapheme = "".join(c for c in unicodedata.normalize("NFKD", lang.lower()) if not unicodedata.combining(c))
    return re.sub(r"\W|_", "", grapheme), embed, lang


def size(grapheme):
    """Length for MIN_CHARS. A Chinese, Japanese or Korean character counts as two: it carries about a word."""
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in grapheme)


def language(text):
    """py3langid's best guess, "" for an empty text. D3lta keeps fastText's answer only above probability 0.5;
    with py3langid 0.4 that cut-off turned a quarter of the English texts of D3lta's synthetic set into unknowns,
    while the best guess is right for 97% of them."""
    if not text:
        return ""
    # py3langid does one numpy product: on one BLAS thread, so no idle BLAS threads spin while the encoder runs
    with _blas.limit(limits=1, user_api="blas"):
        return _lid.classify(text)[0]


def match_type(a, b, cos):
    """D3lta's rule for a pair of entries (dicts with "grapheme", "size" and "lang", from PostIndex.entry).
    Returns "copy-pasta", "rewording", "translation", or None (close, but not a match).
    One change from D3lta: an unknown language counts as the same language, not as a translation."""
    if cos < FLOOR or min(a["size"], b["size"]) < MIN_CHARS:
        return None
    if a["lang"] and b["lang"] and a["lang"] != b["lang"]:
        return "translation" if cos >= LANGUAGE else None
    if Levenshtein.normalized_similarity(a["grapheme"], b["grapheme"]) > GRAPHEME:
        return "copy-pasta"
    return "rewording" if cos >= SEMANTIC else None


def cosines(a, b):
    """a @ b for unit vectors, in torch like the encoder: after a numpy product, numpy's BLAS threads keep spinning
    for a while and slow the next encoding about eightfold."""
    return (torch.from_numpy(a) @ torch.from_numpy(b)).numpy()


class Embedder:
    """The sentence model. Each stored text is embedded once: vectors are kept by a hash of the text, in memory
    and in CACHE, so a restart does not recompute them. Only texts the server stores (posts, story claims) are
    kept; a text that is only searched for is embedded and forgotten. Nothing about who shared a post is kept."""
    _shared = {}

    @classmethod
    def shared(cls, model=MODEL, cache=CACHE):
        """One per process: the backend builds a new Grouper at each reset, and the model takes seconds to load."""
        if (model, cache) not in cls._shared:
            cls._shared[model, cache] = cls(model, cache)
        return cls._shared[model, cache]

    def __init__(self, model=MODEL, cache=CACHE):
        self.model_name = model
        self.model = SentenceTransformer(model)
        self.dim = self.model.get_embedding_dimension()
        self.path = Path(cache) if cache else None
        self.known, self.unsaved = {}, False
        if self.path and self.path.exists():
            z = np.load(self.path)
            if str(z["model"]) == model:
                self.known = dict(zip(z["keys"].tolist(), z["vectors"]))

    def key(self, text):
        return hashlib.sha256(text.encode()).hexdigest()[:32]

    def __call__(self, texts, keep=True):
        """Unit-length vectors, one row per text. keep=False: do not remember the new ones."""
        keys = [self.key(t) for t in texts]
        todo = {k: t for k, t in zip(keys, texts) if k not in self.known}
        new = {}
        if todo:
            vectors = self.model.encode(list(todo.values()), batch_size=64, normalize_embeddings=True,
                                        convert_to_numpy=True, show_progress_bar=False)
            new = dict(zip(todo, vectors.astype(np.float32)))
            if keep:
                self.known.update(new)
                self.unsaved = True
        return np.stack([self.known.get(k, new.get(k)) for k in keys]) if keys else np.zeros((0, self.dim), np.float32)

    def save(self):
        if self.path and self.unsaved:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            np.savez(self.path, model=self.model_name, keys=np.array(list(self.known)), vectors=np.stack(list(self.known.values())))
            self.unsaved = False


class PostIndex:
    """Texts in memory with their cleaned forms, language and embedding. Search is exact: one product of the
    query's vector with every stored vector."""

    def __init__(self, embedder):
        self.embed = embedder
        self.items = []
        self.vectors = np.zeros((0, embedder.dim), np.float32)

    def entry(self, text, **fields):
        grapheme, to_embed, lang = clean(text)
        return {**fields, "text": text, "grapheme": grapheme, "size": size(grapheme), "to_embed": to_embed, "lang": language(lang)}

    def add(self, entries):
        """entries: dicts with at least "text". Returns them with their cleaned forms added."""
        entries = [self.entry(**e) for e in entries]
        if entries:
            self.vectors = np.vstack([self.vectors, self.embed([e["to_embed"] for e in entries])])
            self.items.extend(entries)
        return entries

    def search(self, text, k=3, floor=FLOOR, matches_only=False, keep=lambda e: True):
        """The k entries closest to text with a cosine of at least floor, closest first, each as
        (entry, cosine, type). type is None when D3lta does not count the pair as a match; matches_only drops those."""
        query = self.entry(text)
        if query["size"] < MIN_CHARS or not self.items:
            return []
        cos = cosines(self.vectors, self.embed([query["to_embed"]], keep=False)[0])
        out = []
        for i in np.argsort(-cos):
            if cos[i] < floor or len(out) == k:
                break
            e = self.items[i]
            if keep(e):
                kind = match_type(query, e, float(cos[i]))
                if kind or not matches_only:
                    out.append((e, round(float(cos[i]), 3), kind))
        return out
