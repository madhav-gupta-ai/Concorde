// Shared by every page. No framework, no build step.

// ---- the opening: once per visit, the two C's of the symbol come together on the line, then the name follows.
// It covers the page while the first data loads. A click or a key ends it early. This script is in <head>, so
// the page is covered (html.splashing, in site.css) before anything is drawn. ----
(function splash() {
  let seen = true;
  try { seen = !!sessionStorage.getItem("concorde-splash"); sessionStorage.setItem("concorde-splash", "1"); } catch (e) {}
  if (seen) return;
  const root = document.documentElement;
  root.classList.add("splashing");
  const start = () => {
    const box = document.createElement("div");
    box.className = "splash"; box.setAttribute("role", "img"); box.setAttribute("aria-label", "Concorde");
    // The symbol is drawn here, the same three strokes as brand/concorde-symbol-on-light.svg, so each can move.
    box.innerHTML = '<div class="lockup"><svg class="sym" viewBox="-10 5 120 90" aria-hidden="true">'
      + '<path class="bar" d="M50 12 L50 88" stroke="#9A97AE" stroke-width="5"/>'
      + '<path class="cl" d="M34.38 38.53 A20 20 0 1 0 34.38 61.47" fill="none" stroke="#FF3B2F" stroke-width="11"/>'
      + '<path class="cr" d="M65.62 38.53 A20 20 0 1 1 65.62 61.47" fill="none" stroke="#0C0B14" stroke-width="11"/>'
      + '</svg><img class="name" src="/brand/concorde-wordmark-on-light.svg" alt=""></div>';
    document.body.append(box);
    let done = false;
    const end = () => { if (done) return; done = true; root.classList.remove("splashing"); box.classList.add("out"); setTimeout(() => box.remove(), 450); removeEventListener("keydown", end); };
    setTimeout(end, matchMedia("(prefers-reduced-motion: reduce)").matches ? 900 : 2350);
    box.addEventListener("click", end); addEventListener("keydown", end);
  };
  document.body ? start() : document.addEventListener("DOMContentLoaded", start);
})();
const CELLS = ["A_yes", "A_no", "B_yes", "B_no", "N_yes", "N_no"];

// What leaves the browser for one rating. Web guests have no profile, so they are side N.
// STUB protocol (one-hot, not private). Replace this one function when privacy/PROTOCOL.md exists.
function encodeBallot(helpful) {
  const cell = helpful ? "N_yes" : "N_no";
  return { protocol: "stub-onehot", v: CELLS.map(c => (c === cell ? 1 : 0)) };
}

async function token() {
  let t = localStorage.getItem("concorde-token");
  if (!t) {
    t = (await (await fetch("/v1/join", { method: "POST" })).json()).token;
    localStorage.setItem("concorde-token", t);
  }
  return t;
}

async function api(path, body) {
  const opts = { headers: { "X-Concorde-Token": await token(), "Content-Type": "application/json" } };
  if (body !== undefined) { opts.method = "POST"; opts.body = JSON.stringify(body); }
  const res = await fetch(path, opts);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || res.statusText);
  return data;
}

// Long-form copy for the editorial pages, when the dataset has any (data/site.json).
const SITE = fetch("/v1/site").then(r => r.json()).catch(() => ({}));

function el(tag, attrs = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === "class") node.className = v; else if (k.startsWith("on")) node.addEventListener(k.slice(2), v); else node.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat(3)) if (kid != null && kid !== false) node.append(kid);
  return node;
}

// Small drawn icons, one stroke weight.
const ICONS = {
  check: "M3 8.5 6.5 12 13 4.5", cross: "M4 4 12 12M12 4 4 12", search: "M7 12A5 5 0 1 0 7 2a5 5 0 0 0 0 10ZM10.7 10.7 14 14",
  bell: "M4 11.5V7.5a4 4 0 0 1 8 0v4l1.2 1.5H2.8ZM6.6 14.3a1.5 1.5 0 0 0 2.8 0", pen: "M3 13l.6-2.8 7.4-7.4 2.2 2.2-7.4 7.4ZM9.6 4.2l2.2 2.2",
  arrow: "M3 8h10M9 4l4 4-4 4", back: "M13 8H3M7 4 3 8l4 4",
  home: "M2.5 7.2 8 2.5l5.5 4.7v5.8a.5.5 0 0 1-.5.5H9.8V9.6H6.2v3.9H3a.5.5 0 0 1-.5-.5Z", bookmark: "M4 2.5h8v11L8 10.6 4 13.5Z",
  rate: "M8 14A6 6 0 1 0 8 2a6 6 0 0 0 0 12ZM5.4 8.2l1.8 1.8 3.4-3.8", calendar: "M2.5 4h11v9.5h-11ZM2.5 6.8h11M5.3 2.3v3M10.7 2.3v3",
  person: "M8 8a2.7 2.7 0 1 0 0-5.4A2.7 2.7 0 0 0 8 8ZM3 13.5c.4-2.4 2.4-3.6 5-3.6s4.6 1.2 5 3.6",
  flag: "M3.5 14V2.5M3.5 3h8.5l-1.8 2.8 1.8 2.8H3.5", comment: "M2.5 3.5h11v7.5H7.5l-3 2.5V11h-2Z", spread: "M9 2 4 9h3.5L7 14l5-7H8.5Z",
  film: "M2.5 3.5h11v9h-11ZM6.8 6l3 2-3 2Z", image: "M2.5 3h11v10h-11ZM2.5 10.5l3-3 2.5 2.5 2-2 3.5 3.5M10.5 6v.1",
  ballot: "M2.5 8h11v5.5h-11ZM5 8V2.5h6V8M6.5 5l1.2 1.2L9.8 4", warning: "M8 2.5 14 13H2ZM8 6.5v3M8 11.2v.1",
  window: "M2.5 3h11v10h-11ZM2.5 6h11M4.5 4.5v.1M6.3 4.5v.1", quote: "M3 11V8a3 3 0 0 1 3-3M3 8h3v3H3ZM9.5 11V8a3 3 0 0 1 3-3M9.5 8h3v3h-3Z",
  box: "M2.5 5 8 2.5 13.5 5v6L8 13.5 2.5 11ZM2.5 5 8 7.5 13.5 5M8 7.5v6", health: "M6.2 2.5h3.6v3.7h3.7v3.6H9.8v3.7H6.2V9.8H2.5V6.2h3.7Z",
  bars: "M3 13.5V8.5M8 13.5V2.5M13 13.5V6", train: "M4 2.5h8V11H4ZM4 7.5h8M5.5 13.5l1-2.5M10.5 13.5l-1-2.5M6 9.5v.1M10 9.5v.1",
  smile: "M8 14A6 6 0 1 0 8 2a6 6 0 0 0 0 12ZM5.5 9.3a3 3 0 0 0 5 0M6 6.3v.1M10 6.3v.1", doc: "M4 2.5h5.5L12 5v8.5H4ZM9.5 2.5V5H12M6 8h4M6 10.5h4",
  globe: "M8 14A6 6 0 1 0 8 2a6 6 0 0 0 0 12ZM2 8h12M8 2c2.2 2 2.2 10 0 12M8 2c-2.2 2-2.2 10 0 12",
  out: "M7 3.5H3.5v9h9V9M9.5 3H13v3.5M13 3 7.5 8.5", star: "M8 2.5l1.7 3.5 3.8.5-2.8 2.7.7 3.8L8 11.2 4.6 13l.7-3.8L2.5 6.5l3.8-.5Z",
  flame: "M8 14c2.5 0 4.2-1.7 4.2-4 0-2.2-1.5-3.2-2-5.5C8.6 5.4 8 6.5 8 7.5 7 7 6.6 5.6 6.8 4 5 5.2 3.8 7.2 3.8 10c0 2.3 1.7 4 4.2 4Z",
  trophy: "M5 3h6v3.5a3 3 0 0 1-6 0ZM5 4H3c0 1.8.8 2.8 2.2 3M11 4h2c0 1.8-.8 2.8-2.2 3M8 9.5V12M5.5 13h5",
};
function ico(name, width = "1.75") {
  const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg"), path = document.createElementNS(ns, "path");
  svg.setAttribute("viewBox", "0 0 16 16"); svg.setAttribute("class", "icon"); svg.setAttribute("aria-hidden", "true");
  for (const [k, v] of Object.entries({ d: ICONS[name], fill: "none", stroke: "currentColor", "stroke-width": width, "stroke-linecap": "round", "stroke-linejoin": "round" })) path.setAttribute(k, v);
  svg.append(path);
  return svg;
}

const cap = s => s.charAt(0).toUpperCase() + s.slice(1);
const count = (n, one, many) => `${n.toLocaleString("en")} ${n === 1 ? one : many || one + "s"}`;
function ago(iso) {
  const min = Math.max(0, (Date.now() - new Date(iso)) / 60000);
  if (min < 60) return count(Math.max(1, Math.round(min)), "minute") + " ago";
  if (min < 48 * 60) return count(Math.round(min / 60), "hour") + " ago";
  return count(Math.round(min / 1440), "day") + " ago";
}

// The age of a story the way a feed writes it: 9h, 3d.
function short(iso) {
  const min = Math.max(1, Math.round((Date.now() - new Date(iso)) / 60000));
  return min < 60 ? min + "m" : min < 48 * 60 ? Math.round(min / 60) + "h" : Math.round(min / 1440) + "d";
}

// The round picture of a story: a drawing for its kind, on one of eight hues. The hue only tells kinds apart.
const KINDS = { "chain message": ["comment", 3], "old footage": ["film", 5], "ai image": ["image", 4], "voting procedure": ["ballot", 7], scam: ["warning", 0],
  "fake site": ["window", 6], "fabricated quote": ["quote", 2], "product recall": ["box", 1], "health rumour": ["health", 3], "misread figure": ["bars", 4],
  "transport rumour": ["train", 2], satire: ["smile", 1], "paperwork rumour": ["doc", 5] };

const STATUS = { noted: "Context added", under_review: "Notes need ratings", no_note: "No note yet", no_agreement: "No agreement" };
const SIGNALS = { impersonation: "Imitates a real site", copy_paste: "Copied word for word", voting: "About how to vote", coordinated: "Reported in sync" };

// Status, and what was noticed about how the story spreads. counts=false leaves the number of reports out.
function chips(story, counts = true) {
  const out = [el("span", { class: "chip " + story.status }, story.status === "noted" && ico("check"), STATUS[story.status])];
  out.push(...signals(story));
  if (counts) out.push(el("span", { class: "chip" }, count(story.reports, "report")));
  return el("div", { class: "chips" }, out);
}

function signals(story) { return Object.entries(SIGNALS).filter(([k]) => story.signals[k]).map(([, label]) => el("span", { class: "chip signal" }, ico("spread"), label)); }

function sources(list) {
  if (!list || !list.length) return null;
  return el("div", { class: "small" }, list.length === 1 ? "Source: " : "Sources: ", list.flatMap((s, i) => [i ? ", " : "", el("a", { href: s.url, target: "_blank", rel: "noopener" }, s.title)]));
}

function rateRow(noteId, requested, after) {
  const row = el("div", { class: "row" }, el("span", { class: "small" }, "Is this note helpful?"));
  const send = async helpful => {
    row.querySelectorAll("button").forEach(b => (b.disabled = true));
    try { await api("/v1/ballots", { note_id: noteId, requested, contribution: encodeBallot(helpful) }); award("rating", row); row.replaceChildren(el("span", { class: "chip yes" }, ico("check"), "Thank you. Your rating was counted.")); }
    catch (e) { row.append(el("span", { class: "small" }, e.message)); }
    if (after) after();
  };
  row.append(el("button", { class: "btn", onclick: () => send(true) }, ico("check"), "Helpful"), el("button", { class: "btn", onclick: () => send(false) }, ico("cross"), "Not helpful"));
  return row;
}

function extraCards(cards) {
  return cards.filter(c => c.type === "factcheck" || c.type === "official").map(c =>
    el("div", { class: "extra" }, el("b", {}, c.type === "factcheck" ? `Fact-check by ${c.publisher}${c.verdict ? " · " + c.verdict : ""}` : `Official information · ${c.service}`),
      el("a", { href: c.url, target: "_blank", rel: "noopener" }, c.headline)));
}

// ---- the post a story started from (extra.origin in the dataset): where it was posted, by whom, its text, and
// its picture when the story is about one. The dataset's post addresses are invented or private, so the link
// opens the post on the story's own page; an origin with a public "url" links out instead.
const PLATFORMS = { instagram: "Instagram", facebook: "Facebook", x: "X", tiktok: "TikTok" };
const platformOf = o => PLATFORMS[o.platform] || cap(o.platform || "a platform");
const postHref = (id, o) => (o && o.url) || `/story?id=${id}#post`;
// The shape of a picture, known from its folder, so the page does not jump when it loads.
const ratioOf = src => (src.includes("/reels/") ? "4 / 5" : src.includes("/posts/") ? "1" : "3 / 2");
function originLine(id, o) {
  if (!o) return null;
  return el("div", { class: "origin" }, ico(o.image ? "image" : "comment", "1.5"), el("b", {}, o.poster), el("span", {}, "on " + platformOf(o)),
    el("a", { href: postHref(id, o), target: o.url ? "_blank" : null, rel: o.url ? "noopener" : null }, "View post", ico("out", "1.6")));
}
function postPicture(id, o, cls) {
  return o && o.image ? el("a", { class: cls, href: postHref(id, o), "aria-label": "The picture in the post" }, el("img", { src: o.image, alt: "", loading: "lazy" })) : null;
}

// One number per note, 0-100, for display only; 50 is the line a note must pass to be shown as agreed.
// It is read off public numbers and changes no decision. A note scored by the bridging model uses the
// model's two numbers, as the extension does. Every other note is decided by its released tally, so its
// number is the helpful share on the side that liked it less: 60% (the rule) is 50, 100% is 100.
function noteScore(n) {
  const c = n.released && n.released.cells, m = n.model, agreed = n.status === "agreed";
  let raw, shares = [];
  if (c) {
    const a = c.A_yes + c.A_no, b = c.B_yes + c.B_no, all = a + b + c.N_yes + c.N_no;
    if (all) shares = a && b ? [c.A_yes / a, c.B_yes / b] : [(c.A_yes + c.B_yes + c.N_yes) / all];
  }
  if (m) raw = m.i_n <= 0.4 ? (m.i_n / 0.4) * 50 : 50 + ((m.i_n - 0.4) / 0.2) * 50;
  else if (shares.length) { const low = Math.min(...shares); raw = low <= 0.6 ? (low / 0.6) * 50 : 50 + ((low - 0.6) / 0.4) * 50; }
  else return null;
  const value = Math.round(Math.min(100, Math.max(0, raw)));
  if (agreed && value < 50) return null; // decided another way (posted by the team): no number
  return { value: agreed ? value : Math.min(value, 49), shares: m ? [] : shares, model: !!m }; // rounding must not lift a note over the line
}
function scoreRow(n) {
  const s = noteScore(n), pct = v => Math.round(v * 100) + "%";
  if (!s) return null;
  return el("div", { class: "score", role: "img", "aria-label": `Concorde score ${s.value} out of 100` },
    el("b", {}, String(s.value)), el("span", { class: "scale" }, el("span", { class: s.value >= 50 ? "hi" : "", style: `width:${s.value}%` })),
    s.shares.length === 2 ? el("span", {}, `Helpful to ${pct(s.shares[0])} and ${pct(s.shares[1])} of the two sides`)
      : s.shares.length ? el("span", {}, `Helpful to ${pct(s.shares[0])} of raters`) : s.model ? el("span", {}, "Scored by the bridging model") : null);
}

// One note, with what the raters decided. card: the server's card for an agreed note (its badge says whether
// both sides were measured). rate=true adds the two buttons to a note still open.
function noteBlock(n, card, rate) {
  const agreed = n.status === "agreed";
  const verdict = agreed ? (card && card.badge === "early" ? "Posted by the team" : card && card.badge !== "cross_side" ? "Agreed by raters" : "Helpful to both sides")
    : n.status === "open" ? "Needs more ratings" : "No agreement";
  return el("div", { class: "note " + n.status },
    el("div", { class: "label" }, el("img", { src: "/brand/concorde-symbol-on-light.svg", alt: "" }), el("b", {}, "Community note"),
      el("span", { class: "chip " + (agreed ? "yes" : n.status === "open" ? "wait" : "") }, agreed && ico("check"), verdict), agreed && card && card.meta ? el("span", {}, cap(card.meta)) : null),
    scoreRow(n), el("p", {}, n.text), sources(n.sources),
    rate && n.status === "open" ? (n.rated ? el("div", { class: "row" }, el("span", { class: "chip yes" }, ico("check"), "You rated this note.")) : rateRow(n.note_id, false)) : null);
}

// A story as it appears in every list. it: {story, scope, extra, notes, cards}, the shape of /v1/feed.
// Notes without agreement stay on the story's own page.
function storyCard(it, { reload, counts = true } = {}) {
  const s = it.story, x = it.extra || {}, href = "/story?id=" + s.id;
  const place = x.region || (it.scope === "world" ? "Worldwide" : it.scope === "france" ? "France" : null);
  const notes = (it.notes || []).filter(n => n.status !== "no_agreement"), total = (it.notes || []).length;
  const [icon, hue] = KINDS[x.category] || ["globe", 7], marks = signals(s);
  return el("article", { class: "story" },
    el("a", { class: "kind k" + hue, href, tabindex: "-1", "aria-hidden": "true" }, ico(icon, "1.5")),
    el("div", { class: "main" },
      el("div", { class: "meta" }, x.category && el("span", {}, cap(x.category)), place && el("span", {}, place),
        el("time", { datetime: s.first_seen, title: "First seen " + ago(s.first_seen) }, short(s.first_seen))),
      el("div", { class: "lede" },
        el("div", {}, el("h2", {}, el("a", { href }, s.title)), s.claim && s.claim !== s.title && el("p", { class: "claim" }, s.claim), originLine(s.id, x.origin)),
        postPicture(s.id, x.origin, "thumb")),
      marks.length ? el("div", { class: "signals" }, marks) : null,
      notes.map(n => noteBlock(n, (it.cards || []).find(c => c.note_id === n.note_id), true)),
      extraCards(it.cards || []),
      el("div", { class: "actions" }, noteForm(s.id, reload),
        el("a", { class: "act", href }, ico("comment", "1.5"), total ? count(total, "note") : "No notes"),
        counts && el("span", { class: "act" }, ico("flag", "1.5"), count(s.reports, "report")),
        s.status !== "noted" && total ? el("span", { class: "state " + s.status }, STATUS[s.status]) : null)));
}

// ---- filters: where, what kind of story, which status, and a search box ----
const PLACES = [["all", "Everywhere"], ["france", "France"], ["world", "Worldwide"]];
function readFilters() { const q = new URLSearchParams(location.search); return { scope: q.get("where") || "all", topic: q.get("topic") || "", region: q.get("region") || "", status: q.get("status") || "", q: q.get("q") || "" }; }
function keepFilters(f) {
  const q = new URLSearchParams(location.search);
  for (const [k, v, off] of [["where", f.scope, "all"], ["topic", f.topic, ""], ["region", f.region, ""], ["status", f.status, ""], ["q", f.q, ""]]) v === off ? q.delete(k) : q.set(k, v);
  history.replaceState(null, "", location.pathname + (q.size ? "?" + q : ""));
}
function matches(it, f) {
  const x = it.extra || {}, s = it.story;
  return (f.scope === "all" || it.scope === f.scope) && (!f.topic || x.category === f.topic) && (!f.region || x.region === f.region)
    && (!f.status || s.status === f.status) && (!f.q || (s.title + " " + s.claim + " " + (x.summary || "")).toLowerCase().includes(f.q.toLowerCase()));
}
// The bar is built once from the stories on hand; change() redraws the list under it.
function filterBar(f, items, change, { status = true } = {}) {
  const values = key => [...new Set(items.map(it => (it.extra || {})[key]).filter(Boolean))].sort((a, b) => a.localeCompare(b));
  const set = (k, v) => { f[k] = v; keepFilters(f); change(); };
  const pick = (key, label, options, names = cap) => options.length ? el("select", { "aria-label": label, onchange: e => set(key, e.target.value) },
    el("option", { value: "" }, label), options.map(o => el("option", { value: o, selected: f[key] === o }, names(o)))) : null;
  const region = pick("region", "Any region", values("region").filter(r => r !== "Worldwide" && r !== "France"), o => o);
  const seg = el("div", { class: "seg", role: "group", "aria-label": "Where" });
  const drawSeg = () => { if (region) { region.hidden = f.scope !== "france"; if (region.hidden && f.region) { region.value = ""; set("region", ""); } }
    seg.replaceChildren(...PLACES.map(([k, label]) => el("button", { class: k === f.scope ? "on" : "", "aria-pressed": String(k === f.scope), onclick: () => { set("scope", k); drawSeg(); } }, label))); };
  drawSeg();
  const search = el("input", { type: "search", placeholder: "Search stories", "aria-label": "Search stories", value: f.q, oninput: e => set("q", e.target.value.trim()) });
  return el("div", { class: "filters" }, search, seg, el("div", { class: "sorts" }, pick("topic", "Any kind", values("category")), region,
    status ? pick("status", "Any status", ["noted", "under_review", "no_note"], o => STATUS[o]) : null));
}
function emptyState(title, text) { return el("div", { class: "card empty" }, el("h2", {}, title), el("p", {}, text)); }

// The frame of every page: the navigation (a rail beside the page, a bar under it on a phone), and a
// side column with what is spreading and the notice that the data is simulated.
async function chrome(active) {
  const links = [["/", "Stories", "home"], ["/watchlist", "Watchlist", "bookmark"], ["/rate", "Rate", "rate"], ["/events", "Events", "calendar"], ["/notifications", "Notifications", "bell"]];
  const item = ([href, label, icon]) => el("a", { href, id: icon === "bell" ? "bell" : null, class: `item i-${label.toLowerCase()}${icon === "bell" ? " bell" : ""}${href === active ? " on" : ""}`, "aria-current": href === active ? "page" : null }, ico(icon, "1.4"), label);
  document.body.prepend(
    el("header", { class: "top" }, el("a", { href: "/" }, el("img", { src: "/brand/concorde-logo-on-light.svg", alt: "Concorde" })),
      el("span", { class: "right" }, el("a", { class: "mepill", href: "/me", "aria-label": "Your progress" }), el("a", { href: "/notifications", class: "bell", "aria-label": "Notifications" }, ico("bell", "1.4")))),
    el("nav", { class: "rail", "aria-label": "Concorde" },
      el("a", { href: "/", class: "logo" }, el("img", { class: "full", src: "/brand/concorde-logo-on-light.svg", alt: "Concorde" }), el("img", { class: "sym", src: "/brand/concorde-symbol-on-light.svg", alt: "Concorde" })),
      links.map(item),
      el("a", { href: "/card", class: "item check" + (active === "/card" ? " on" : ""), "aria-current": active === "/card" ? "page" : null, "aria-label": "Check a post", title: "Check a post" }, ico("search", "1.9"), el("span", {}, "Check a post")),
      el("a", { href: "/me", class: "me" + (active === "/me" ? " on" : ""), title: "Your progress" }, el("span", { class: "merit" }), el("span", {}, el("b", {}, "Guest"), el("span", { class: "melevel" })))));
  const trends = el("section", { class: "trends", hidden: true }, el("h2", {}, "Spreading now")), today = el("section", { hidden: true }, el("h2", {}, "In numbers"));
  document.body.append(el("aside", { class: "side" }, youPanel(), trends, today,
    el("footer", { class: "foot" },
      el("span", {}, "Concorde is a prototype. The stories, notes and events on this site are simulated; the people, parties and outlets in them are invented."),
      el("a", { href: "/partners" }, "Partner view"), el("a", { href: "/privacy" }, "What an observer sees"),
      el("a", { href: "/pitch/" }, "Pitch"), el("a", { href: "/share/" }, "iPhone share page"),
      el("a", { href: "https://github.com/madhav-gupta-ai/Concorde/releases/tag/android-latest" }, "Android app"),
      el("a", { href: "https://github.com/madhav-gupta-ai/Concorde" }, "Source code"))),
    el("div", { id: "toasts" }));
  drawMe(); watchNotifications();
  // The side column: the five most reported stories, and three numbers of the day.
  try {
    const top = (await api("/v1/feed?scope=all&n=200")).sort((a, b) => b.story.reports - a.story.reports).slice(0, 5);
    trends.append(...top.map(it => el("a", { class: "trend", href: "/story?id=" + it.story.id },
      el("i", { class: "kind k" + (KINDS[(it.extra || {}).category] || ["globe", 7])[1], "aria-hidden": "true" }, ico((KINDS[(it.extra || {}).category] || ["globe", 7])[0], "1.5")),
      el("span", {}, [(it.extra || {}).category && cap(it.extra.category), (it.extra || {}).region || (it.scope === "france" ? "France" : "Worldwide")].filter(Boolean).join(" · ")),
      el("b", {}, it.story.title), el("span", {}, count(it.story.reports, "report") + " · " + STATUS[it.story.status]))));
    trends.hidden = !top.length;
    const st = await (await fetch("/v1/stats")).json(), f = n => n.toLocaleString("en");
    today.append(el("dl", {}, [["Reports in the last 24 hours", st.reports_24h], ["Notes agreed", st.notes_agreed], ["Ratings counted", st.ratings]].map(([k, v]) => el("div", {}, el("dt", {}, k), el("dd", {}, f(v))))));
    today.hidden = false;
  } catch (e) {}
}

// Notifications: ask the server every 20 seconds for anything new for this visitor.
// Shown as a toast on the page, and as a system notification when the visitor allowed them.
async function watchNotifications() {
  let since = +(localStorage.getItem("concorde-seen") || -1);
  const tick = async () => {
    try {
      const r = await api("/v1/notifications" + (since >= 0 ? "?since=" + since : ""));
      if (since >= 0) for (const n of r.notifications) showNotification(n);
      since = r.latest; localStorage.setItem("concorde-seen", since);
    } catch (e) {}
  };
  tick(); setInterval(tick, 20000);
}

function notificationLink(n) { return n.kind === "rating_needed" ? "/rate" : n.story_id ? "/story?id=" + n.story_id : "/notifications"; }

function showNotification(n) {
  const toast = el("a", { class: "toast", href: notificationLink(n) }, el("b", {}, n.title), el("div", {}, n.body));
  document.getElementById("toasts").append(toast);
  setTimeout(() => toast.remove(), 12000);
  document.querySelectorAll(".bell").forEach(b => b.classList.add("new"));
  if (window.Notification && Notification.permission === "granted") {
    const sys = new Notification(n.title, { body: n.body, icon: "/brand/icon-512.png", tag: "concorde-" + n.id });
    sys.onclick = () => { window.focus(); location.href = notificationLink(n); };
  }
}

// A small form to propose a note on a story. onDone runs after the note is accepted.
function noteForm(storyId, onDone) {
  const text = el("textarea", { rows: 3, maxlength: 500, "aria-label": "Your note", placeholder: "What should people know about this post? Is it real, is it recent, where is it from? Write about the post, not the person." });
  const url = el("input", { type: "url", "aria-label": "Link to your source", placeholder: "Link to your source (needed)" });
  const title = el("input", { type: "text", "aria-label": "Name of the source", placeholder: "Name of the source" });
  const msg = el("span", { class: "small" });
  const send = async () => {
    try { await api("/v1/notes", { story_id: storyId, text: text.value, sources: [{ title: title.value, url: url.value }] }); msg.textContent = "Thank you. Your note is now waiting for ratings."; award("note", msg); if (onDone) setTimeout(onDone, 900); }
    catch (e) { msg.textContent = e.message; }
  };
  const form = el("div", { class: "noteform", hidden: true }, text, url, title, el("div", { class: "row" }, msg, el("button", { class: "btn primary", onclick: send }, "Post note")));
  const open = el("button", { class: "act btn quiet", "aria-expanded": "false", onclick: () => { open.setAttribute("aria-expanded", String(form.toggleAttribute("hidden") === false)); if (!form.hidden) text.focus(); } }, ico("pen"), "Write a note");
  return [open, form];
}

function mockup() {}

function every(seconds, fn) { fn(); setInterval(fn, seconds * 1000); }

// A small bar chart of reports per six-hour window over the last week (from /v1/stories/{id}).
function spark(timeline, w = 140, h = 28) {
  const max = Math.max(1, ...timeline.map(t => t.reports)), bw = w / timeline.length;
  const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`); svg.setAttribute("width", w); svg.setAttribute("height", h); svg.setAttribute("role", "img");
  svg.setAttribute("style", "max-width:100%;height:auto;display:block");
  svg.setAttribute("aria-label", "Reports per six hours over the last week");
  timeline.forEach((t, i) => {
    const r = document.createElementNS(ns, "rect"), bh = Math.max(t.reports ? 2 : 0.5, (t.reports / max) * (h - 2));
    r.setAttribute("x", i * bw + 0.5); r.setAttribute("y", h - bh); r.setAttribute("width", bw - 1); r.setAttribute("height", bh); r.setAttribute("rx", Math.min(2, (bw - 1) / 2));
    r.setAttribute("fill", i >= timeline.length - 1 ? "#ff3b2f" : "#0c0b14");
    const tip = document.createElementNS(ns, "title"); tip.textContent = `${t.start.replace("T", " ").slice(0, 16)} UTC: ${t.reports}`; r.append(tip);
    svg.append(r);
  });
  return svg;
}

function seededBanner(health) {
  if (health.data && health.data.timeline) return "Seeded data: " + health.data.timeline + ". ";
  return "";
}

// The "high risk now" block of the partner view (from /v1/alerts).
function alertCards(list) {
  return list.map(a => el("a", { class: "card alert " + a.level, href: "/story?view=partners&id=" + a.story.id },
    el("div", { class: "small" }, (a.level === "high" ? "High risk" : "Elevated") + ` · ${a.reports_24h.toLocaleString("en")} reports in 24 hours · ${a.per_hour.toLocaleString("en")} per hour since it appeared`),
    el("h2", {}, a.story.title), el("div", { class: "small" }, a.reasons.join(" · "))));
}

async function statsLine(node) {
  const s = await (await fetch("/v1/stats")).json(), f = n => n.toLocaleString("en");
  node.textContent = `${f(s.stories)} stories · ${f(s.reports)} reports from ${f(s.reporters)} people (${f(s.reports_24h)} in the last 24 hours) · ${f(s.notes)} notes: ${f(s.notes_agreed)} agreed, ${f(s.notes_no_agreement)} without agreement, ${f(s.notes_open)} under review · ${f(s.ratings)} ratings counted`;
}

// ---- progress: points, a level, a daily goal and a streak. All of it lives in this browser (localStorage);
// the server is never told, and nothing here ranks one person against another. ----
const POINTS = { rating: 10, note: 50, check: 5 }, GOAL = 3;
const LEVELS = [[0, "Newcomer"], [30, "Reader"], [80, "Rater"], [160, "Regular"], [300, "Bridge builder"], [500, "Sentinel"], [800, "Guardian"], [1200, "Pillar"]];
const dayKey = (d = new Date()) => d.toLocaleDateString("sv");
function game() {
  let g = {}; try { g = JSON.parse(localStorage.getItem("concorde-game")) || {}; } catch (e) {}
  return { points: 0, ratings: 0, notes: 0, checks: 0, days: {}, badges: [], ...g };
}
function level(points) {
  let i = 0; while (i + 1 < LEVELS.length && points >= LEVELS[i + 1][0]) i++;
  const next = LEVELS[i + 1] ? LEVELS[i + 1][0] : null;
  return { n: i + 1, name: LEVELS[i][1], next, frac: next ? (points - LEVELS[i][0]) / (next - LEVELS[i][0]) : 1 };
}
// Days in a row with at least one rating, ending today (or yesterday, until today's first rating).
function streak(g) {
  const d = new Date(); if (!g.days[dayKey(d)]) d.setDate(d.getDate() - 1);
  let n = 0; while (g.days[dayKey(d)]) { n++; d.setDate(d.getDate() - 1); }
  return n;
}
const BADGES = [
  { id: "first", icon: "check", name: "First rating", text: "Rate one note.", test: g => g.ratings >= 1 },
  { id: "goal", icon: "spread", name: "Daily goal", text: `Rate ${GOAL} notes in one day.`, test: g => Object.values(g.days).some(n => n >= GOAL) },
  { id: "ten", icon: "star", name: "Ten ratings", text: "Rate ten notes.", test: g => g.ratings >= 10 },
  { id: "streak3", icon: "flame", name: "Three days running", text: "Rate on three days in a row.", test: g => streak(g) >= 3 },
  { id: "writer", icon: "pen", name: "First note", text: "Write a note with a source.", test: g => g.notes >= 1 },
  { id: "checker", icon: "search", name: "First check", text: "Check a post you doubt.", test: g => g.checks >= 1 },
  { id: "fifty", icon: "trophy", name: "Fifty ratings", text: "Rate fifty notes.", test: g => g.ratings >= 50 },
  { id: "streak7", icon: "flame", name: "A full week", text: "Rate on seven days in a row.", test: g => streak(g) >= 7 },
];
// The level as a ring that fills towards the next one, with the level's number inside.
function ring(lv, number = true) {
  const ns = "http://www.w3.org/2000/svg", svg = document.createElementNS(ns, "svg"), c = 2 * Math.PI * 20;
  svg.setAttribute("viewBox", "0 0 48 48"); svg.setAttribute("class", "ring"); svg.setAttribute("role", "img"); svg.setAttribute("aria-label", `Level ${lv.n}`);
  for (const [cls, off] of [["bg", 0], ["fg", c * (1 - Math.max(0.03, Math.min(1, lv.frac)))]]) {
    const o = document.createElementNS(ns, "circle");
    for (const [k, v] of Object.entries({ cx: 24, cy: 24, r: 20, class: cls, "stroke-dasharray": c, "stroke-dashoffset": off, transform: "rotate(-90 24 24)" })) o.setAttribute(k, v);
    svg.append(o);
  }
  const t = document.createElementNS(ns, "text");
  for (const [k, v] of Object.entries({ x: 24, y: 25, "text-anchor": "middle", "dominant-baseline": "middle" })) t.setAttribute(k, v);
  t.textContent = lv.n; if (number) svg.append(t);
  return svg;
}
// Every place the level is shown: the pill on top, the rail, and the card of the side column.
function drawMe() {
  const g = game(), lv = level(g.points), run = streak(g);
  document.querySelectorAll(".mepill").forEach(node => node.replaceChildren(...[ring(lv, false), el("span", {}, "Level " + lv.n), run ? el("span", { class: "flame", title: count(run, "day") + " in a row" }, ico("flame", "1.5"), run) : null].filter(Boolean)));
  document.querySelectorAll(".merit").forEach(node => node.replaceChildren(ring(lv)));
  document.querySelectorAll(".melevel").forEach(node => (node.textContent = `Level ${lv.n} · ${lv.name}`));
  const you = document.getElementById("you"); if (you) you.replaceWith(youPanel());
}
const still = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
function pop(text, anchor) {
  if (still()) return;
  const r = anchor && anchor.isConnected ? anchor.getBoundingClientRect() : { left: innerWidth / 2, top: innerHeight / 2, width: 0 };
  const node = el("div", { class: "pop", style: `left:${r.left + r.width / 2 - 14}px;top:${r.top - 8}px` }, text);
  document.body.append(node); setTimeout(() => node.remove(), 950);
}
function winToast(title, body) {
  const box = document.getElementById("toasts"); if (!box) return;
  const toast = el("a", { class: "toast win", href: "/me" }, el("b", {}, title), el("div", {}, body));
  box.append(toast); setTimeout(() => toast.remove(), 7000);
}
// Called when the server accepted a rating, a note or a check. anchor: the control the points rise from.
function award(kind, anchor) {
  const g = game(), before = level(g.points).n, day = dayKey();
  g.points += POINTS[kind]; g[kind + "s"] += 1;
  if (kind === "rating") g.days[day] = (g.days[day] || 0) + 1;
  const fresh = BADGES.filter(b => !g.badges.includes(b.id) && b.test(g)); g.badges.push(...fresh.map(b => b.id));
  localStorage.setItem("concorde-game", JSON.stringify(g));
  drawMe(); pop("+" + POINTS[kind], anchor);
  const lv = level(g.points);
  // At most two messages at once: a new level first, then the day's goal, then a medal.
  const wins = [];
  if (lv.n > before) wins.push([`Level ${lv.n}: ${lv.name}`, lv.next ? `${lv.next - g.points} points to the next level.` : "The top level."]);
  if (kind === "rating" && g.days[day] === GOAL) wins.push(["Daily goal reached", `${GOAL} notes rated today. ${count(streak(g), "day")} in a row.`]);
  for (const b of fresh) if (b.id !== "goal") wins.push(["Medal earned: " + b.name, b.text]);
  wins.slice(0, 2).forEach(w => winToast(...w));
  document.dispatchEvent(new CustomEvent("concorde-game"));
}
// The visitor's own card: level, points, streak and today's goal.
function youPanel() {
  const g = game(), lv = level(g.points), today = g.days[dayKey()] || 0;
  return el("section", { class: "you", id: "you" }, el("h2", {}, "Your progress"),
    el("a", { class: "lvl", href: "/me" }, ring(lv), el("span", {}, el("b", {}, `Level ${lv.n} · ${lv.name}`), el("span", {}, lv.next ? `${lv.next - g.points} points to level ${lv.n + 1}` : "The top level"))),
    el("div", { class: "trio" }, [[g.points.toLocaleString("en"), "points"], [streak(g), "day streak"], [`${Math.min(today, GOAL)}/${GOAL}`, "today's goal"]].map(([v, l]) => el("div", {}, el("b", {}, v), el("span", {}, l)))),
    el("a", { class: "btn primary", href: "/rate" }, today >= GOAL ? "Keep rating" : g.ratings ? "Rate a note" : "Rate your first note", ico("arrow")));
}

// A number that counts up once, when it first appears.
function countUp(node, to) {
  const f = n => Math.round(n).toLocaleString("en");
  if (still() || !window.requestAnimationFrame) return void (node.textContent = f(to));
  const t0 = performance.now(), run = t => { const p = Math.min(1, (t - t0) / 900); node.textContent = f(to * (1 - Math.pow(1 - p, 4))); if (p < 1) requestAnimationFrame(run); };
  requestAnimationFrame(run);
}
