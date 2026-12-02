"""
Word of the Day & Mini-Sentence Builder  (v2)
---------------------------------------------
Zero dependencies: just Python 3 (standard library only).

Run:   python3 app.py
Open:  http://127.0.0.1:8000

Features
  - Word of the day (+ prev / next / random), phonetics, pronunciation button
  - Write your own sentence; a checker confirms the word is used, then saves it
  - Stats: sentences, words practiced, day streak, quiz accuracy
  - My sentences: search, favorites, edit, delete, export to CSV
  - Quiz: fill in the blank
  - Word index with your progress
  - Dark mode (follows your system setting)

Data is stored in a local SQLite file (sentences.db) next to this script.
"""

import csv
import datetime
import html
import io
import random
import re
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

DB_PATH = Path(__file__).with_name("sentences.db")
HOST, PORT = "127.0.0.1", 8000
MAX_LEN = 300

# ---------------------------------------------------------------- word list
# (word, phonetic, part of speech, definition, example)
# Add your own words here. The example MUST contain the word (used by the quiz).
WORDS = [
    ("ephemeral", "/ɪˈfɛm(ə)rəl/", "adjective", "Lasting for a very short time.",
     "The beauty of cherry blossoms is ephemeral, gone within a week."),
    ("serendipity", "/ˌsɛrənˈdɪpɪti/", "noun", "Finding something good by happy accident.",
     "Meeting my best friend in a rainy bus queue was pure serendipity."),
    ("petrichor", "/ˈpɛtrɪkɔːr/", "noun", "The pleasant smell of rain falling on dry ground.",
     "She opened the window and breathed in the petrichor."),
    ("luminous", "/ˈluːmɪnəs/", "adjective", "Giving off light; bright or glowing.",
     "The luminous moon lit the whole valley."),
    ("ubiquitous", "/juːˈbɪkwɪtəs/", "adjective", "Seeming to be present everywhere at once.",
     "Smartphones have become ubiquitous in modern life."),
    ("mellifluous", "/məˈlɪfluəs/", "adjective", "Sweet and smooth to hear.",
     "The singer's mellifluous voice calmed the whole room."),
    ("eloquent", "/ˈɛləkwənt/", "adjective", "Able to speak or write clearly and persuasively.",
     "Her eloquent speech moved the audience to tears."),
    ("resilient", "/rɪˈzɪliənt/", "adjective", "Able to recover quickly from difficulties.",
     "Children are often more resilient than adults expect."),
    ("labyrinth", "/ˈlæbərɪnθ/", "noun", "A complicated network of paths that is easy to get lost in.",
     "We wandered through the labyrinth of narrow streets in the old medina."),
    ("quixotic", "/kwɪkˈsɒtɪk/", "adjective", "Idealistic in a way that is impractical.",
     "His quixotic plan to plant a forest in the desert inspired many."),
    ("halcyon", "/ˈhælsiən/", "adjective", "Calm, peaceful, and happy, often of a past time.",
     "He remembered the halcyon summers of his childhood."),
    ("ineffable", "/ɪnˈɛfəbəl/", "adjective", "Too great or deep to be put into words.",
     "Standing at the edge of the ocean, she felt an ineffable peace."),
    ("pernicious", "/pərˈnɪʃəs/", "adjective", "Harmful in a gradual, hard-to-notice way.",
     "Rumours can have a pernicious effect on a small community."),
    ("candor", "/ˈkændər/", "noun", "Honesty and openness in speech.",
     "I appreciated her candor when she told me the draft needed work."),
    ("wistful", "/ˈwɪstfəl/", "adjective", "Full of quiet, longing sadness.",
     "He gave a wistful smile as the train pulled away."),
    ("gregarious", "/ɡrɪˈɡɛəriəs/", "adjective", "Enjoying the company of other people.",
     "My gregarious uncle talks to everyone at the market."),
    ("meticulous", "/məˈtɪkjələs/", "adjective", "Showing great attention to detail.",
     "The watchmaker was meticulous about every tiny gear."),
    ("nostalgia", "/nɒˈstældʒə/", "noun", "A sentimental longing for the past.",
     "The old song filled him with nostalgia for his school days."),
    ("tenacious", "/təˈneɪʃəs/", "adjective", "Holding firmly to something; persistent.",
     "A tenacious reporter, she chased the story for three years."),
    ("zenith", "/ˈzɛnɪθ/", "noun", "The highest point; the peak.",
     "The sun reached its zenith at noon."),
    ("effervescent", "/ˌɛfərˈvɛsənt/", "adjective", "Bubbly; lively and enthusiastic.",
     "Her effervescent laugh made everyone around her smile."),
    ("languid", "/ˈlæŋɡwɪd/", "adjective", "Slow, relaxed, and without energy.",
     "We spent a languid afternoon reading in the garden."),
    ("benevolent", "/bəˈnɛvələnt/", "adjective", "Kind, generous, and wishing others well.",
     "The benevolent old teacher paid for her students' books."),
    ("ambiguous", "/æmˈbɪɡjuəs/", "adjective", "Open to more than one meaning.",
     "The ending of the film was deliberately ambiguous."),
    ("catharsis", "/kəˈθɑːrsɪs/", "noun", "A release of strong emotions that brings relief.",
     "Writing in her journal gave her a sense of catharsis."),
    ("whimsical", "/ˈwɪmzɪkəl/", "adjective", "Playfully odd or fanciful.",
     "The café was decorated in a whimsical style, with teacups hanging from the ceiling."),
    ("equanimity", "/ˌɛkwəˈnɪmɪti/", "noun", "Calmness and composure, especially under stress.",
     "She handled the crisis with remarkable equanimity."),
    ("pragmatic", "/præɡˈmætɪk/", "adjective", "Dealing with things sensibly and practically.",
     "Take a pragmatic approach: fix the biggest problem first."),
    ("vivid", "/ˈvɪvɪd/", "adjective", "Producing strong, clear images in the mind.",
     "He gave a vivid description of the storm."),
    ("solitude", "/ˈsɒlɪtjuːd/", "noun", "The state of being alone, often peacefully.",
     "She enjoyed the solitude of an early morning walk."),
    # ---- added in v2
    ("sanguine", "/ˈsæŋɡwɪn/", "adjective", "Optimistic, especially in a difficult situation.",
     "Despite the setbacks, she remained sanguine about the project's future."),
    ("ebullient", "/ɪˈbʌliənt/", "adjective", "Cheerful and full of energy.",
     "The ebullient crowd cheered as the team walked out."),
    ("obfuscate", "/ˈɒbfʌskeɪt/", "verb", "To make something unclear or hard to understand.",
     "Some politicians obfuscate the truth with long, vague statements."),
    ("serene", "/səˈriːn/", "adjective", "Calm, peaceful, and untroubled.",
     "The lake was serene at dawn."),
    ("ardent", "/ˈɑːdənt/", "adjective", "Very enthusiastic or passionate.",
     "He was an ardent supporter of the local library."),
    ("cacophony", "/kəˈkɒfəni/", "noun", "A harsh, unpleasant mixture of loud sounds.",
     "A cacophony of car horns filled the street."),
    ("lucid", "/ˈluːsɪd/", "adjective", "Clearly expressed and easy to understand.",
     "She gave a lucid explanation that everyone understood."),
    ("juxtapose", "/ˈdʒʌkstəpəʊz/", "verb", "To place side by side to show a contrast.",
     "The artist likes to juxtapose old photographs with bright paint."),
    ("perennial", "/pəˈrɛniəl/", "adjective", "Lasting a very long time; constantly recurring.",
     "Traffic jams are a perennial problem in big cities."),
    ("sagacious", "/səˈɡeɪʃəs/", "adjective", "Having good judgment; wise.",
     "The sagacious judge saw through the lie at once."),
    ("verdant", "/ˈvɜːdənt/", "adjective", "Green with grass or plants.",
     "After the rains, the hills turned verdant."),
    ("trepidation", "/ˌtrɛpɪˈdeɪʃən/", "noun", "Fear or anxiety about what may happen.",
     "He opened the exam paper with trepidation."),
    ("alacrity", "/əˈlækrɪti/", "noun", "Brisk and cheerful readiness.",
     "She accepted the invitation with alacrity."),
    ("laconic", "/ləˈkɒnɪk/", "adjective", "Using very few words.",
     "His laconic reply was simply: no."),
    ("magnanimous", "/mæɡˈnænɪməs/", "adjective", "Generous and forgiving, especially towards a rival.",
     "The champion was magnanimous in victory."),
    ("nebulous", "/ˈnɛbjələs/", "adjective", "Vague and unclear.",
     "Their plans for the trip were still nebulous."),
    ("paradigm", "/ˈpærədaɪm/", "noun", "A typical model or pattern of how something works.",
     "The discovery created a new paradigm in physics."),
    ("reverie", "/ˈrɛvəri/", "noun", "A state of pleasant daydreaming.",
     "A knock at the door broke her reverie."),
    ("stoic", "/ˈstəʊɪk/", "adjective", "Enduring pain or hardship without complaint.",
     "The old farmer was stoic about the lost harvest."),
    ("surreptitious", "/ˌsʌrəpˈtɪʃəs/", "adjective", "Done secretly so as not to be noticed.",
     "He cast a surreptitious glance at his phone."),
    ("tranquil", "/ˈtræŋkwɪl/", "adjective", "Calm and peaceful.",
     "The tranquil village was perfect for a quiet weekend."),
    ("unassuming", "/ˌʌnəˈsjuːmɪŋ/", "adjective", "Modest; not drawing attention to oneself.",
     "Despite his fame, he was an unassuming man."),
    ("vicarious", "/vɪˈkɛəriəs/", "adjective", "Felt through someone else's experience.",
     "I got a vicarious thrill from watching her adventures."),
    ("wanderlust", "/ˈwɒndəlʌst/", "noun", "A strong desire to travel.",
     "Wanderlust drove her to visit forty countries."),
    ("zealous", "/ˈzɛləs/", "adjective", "Full of energy and enthusiasm for a cause.",
     "The zealous volunteers cleaned the whole beach."),
    ("diligent", "/ˈdɪlɪdʒənt/", "adjective", "Careful and hardworking.",
     "A diligent student, he reviewed his notes every night."),
    ("enigma", "/ɪˈnɪɡmə/", "noun", "A puzzling person, thing or situation.",
     "The old clockmaker remained an enigma to the town."),
    ("fortuitous", "/fɔːˈtjuːɪtəs/", "adjective", "Happening by chance, often luckily.",
     "Their meeting was fortuitous; neither had planned to be there."),
    ("incandescent", "/ˌɪnkænˈdɛsənt/", "adjective", "Glowing brightly, as if with heat.",
     "The incandescent sparks lit up the night sky."),
]


def word_of_the_day_index(today=None):
    today = today or datetime.date.today()
    return today.toordinal() % len(WORDS)


# ----------------------------------------------------------------- database
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def now_str():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def init_db():
    with db() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS sentences (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   word TEXT NOT NULL,
                   sentence TEXT NOT NULL,
                   created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
               )"""
        )
        # v2 migration: favorites column (safe on databases created by v1)
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(sentences)")]
        if "favorite" not in cols:
            conn.execute("ALTER TABLE sentences ADD COLUMN favorite INTEGER NOT NULL DEFAULT 0")
        conn.execute(
            """CREATE TABLE IF NOT EXISTS quiz_results (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   word TEXT NOT NULL,
                   correct INTEGER NOT NULL,
                   created_at TEXT NOT NULL
               )"""
        )


# ------------------------------------------------------------- the "script"
def word_pattern(word):
    """Regex matching the word as a whole word, allowing simple endings and inflections."""
    forms = [re.escape(word)]
    if word.endswith("e"):
        forms.append(re.escape(word[:-1]) + "ing")
    if word.endswith("y"):
        forms += [re.escape(word[:-1]) + "ies", re.escape(word[:-1]) + "ied"]
    return r"\b(?:" + "|".join(forms) + r")(?:s|es|ed|d|ing|ly|ally|ness)?\b"


def contains_word(sentence, word):
    return re.search(word_pattern(word), sentence, re.IGNORECASE) is not None


def check_sentence(sentence, word, exclude_id=None):
    """Returns (ok, message)."""
    if len(sentence.split()) < 4:
        return False, "Write a full sentence (at least 4 words)."
    if len(sentence) > MAX_LEN:
        return False, f"Keep it under {MAX_LEN} characters."
    if not contains_word(sentence, word):
        return False, f"Your sentence doesn't include the word “{word}”. Try again!"
    with db() as conn:
        dup = conn.execute(
            "SELECT 1 FROM sentences WHERE lower(sentence) = lower(?) AND id != ?",
            (sentence, exclude_id or -1),
        ).fetchone()
    if dup:
        return False, "You've already saved that exact sentence. Try a new one!"
    return True, "Nice one! Your sentence was saved."


def get_stats():
    with db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM sentences").fetchone()[0]
        words = conn.execute("SELECT COUNT(DISTINCT word) FROM sentences").fetchone()[0]
        favs = conn.execute("SELECT COUNT(*) FROM sentences WHERE favorite = 1").fetchone()[0]
        days = {
            datetime.date.fromisoformat(r[0])
            for r in conn.execute("SELECT DISTINCT date(created_at) FROM sentences")
            if r[0]
        }
        q_total = conn.execute("SELECT COUNT(*) FROM quiz_results").fetchone()[0]
        q_right = conn.execute("SELECT COUNT(*) FROM quiz_results WHERE correct = 1").fetchone()[0]

    # streak = consecutive days with at least one sentence, ending today
    # (or yesterday, so your streak isn't lost before you've practiced today)
    day = datetime.date.today()
    if day not in days:
        day -= datetime.timedelta(days=1)
    streak = 0
    while day in days:
        streak += 1
        day -= datetime.timedelta(days=1)

    return {
        "total": total, "words": words, "favs": favs, "streak": streak,
        "q_total": q_total, "q_right": q_right,
        "accuracy": f"{round(100 * q_right / q_total)}%" if q_total else "–",
    }


# --------------------------------------------------------------------- html
e = html.escape

CSS = """
:root { --bg:#faf7f2; --card:#fff; --ink:#2b2b2b; --muted:#777; --line:#e7e0d6; --accent:#c2410c;
        --ok:#15803d; --okbg:#dcfce7; --bad:#b91c1c; --badbg:#fee2e2; --mark:#fde68a; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#171512; --card:#211f1b; --ink:#ece7df; --muted:#9a948a; --line:#38342d; --accent:#fb923c;
          --ok:#86efac; --okbg:#14301f; --bad:#fca5a5; --badbg:#3b1717; --mark:#6b5a12; }
}
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--ink); font-family: Georgia, 'Times New Roman', serif; line-height:1.5; }
main { max-width:700px; margin:0 auto; padding:24px 20px 64px; }
header { display:flex; justify-content:space-between; align-items:center; margin-bottom:20px;
         font-family: system-ui, sans-serif; font-size:.9rem; flex-wrap:wrap; gap:8px; }
header b { letter-spacing:.12em; text-transform:uppercase; color:var(--muted); font-weight:600; font-size:.8rem; }
header nav a { color:var(--accent); margin-left:14px; text-decoration:none; }
header nav a:hover { text-decoration:underline; }
.card { background:var(--card); border:1px solid var(--line); border-radius:14px; padding:24px; margin-bottom:20px; }
.word { font-size:2.6rem; margin:0; display:inline-block; }
.phon { color:var(--muted); font-family: system-ui, sans-serif; margin:4px 0 0; display:inline-block; }
.pos { font-style:italic; color:var(--accent); margin:14px 0 4px; }
.example { color:var(--muted); border-left:3px solid var(--line); padding-left:12px; margin-top:14px; }
.nav { margin-top:18px; font-family: system-ui, sans-serif; font-size:.9rem; display:flex; gap:16px; flex-wrap:wrap; }
.nav a { color:var(--accent); text-decoration:none; }
.nav a:hover { text-decoration:underline; }
textarea, input[type=text], input[type=search] { width:100%; padding:12px; font:inherit; color:var(--ink);
  background:var(--bg); border:1px solid var(--line); border-radius:10px; }
textarea { min-height:90px; resize:vertical; }
button, .btn { font:inherit; font-family: system-ui, sans-serif; background:var(--accent); color:#fff; border:0;
  border-radius:10px; padding:10px 18px; cursor:pointer; margin-top:10px; text-decoration:none; display:inline-block; }
button.ghost { background:none; color:var(--muted); padding:2px 6px; margin:0; font-size:.85rem; border:0; }
button.ghost:hover { color:var(--accent); }
button.speak { background:var(--bg); border:1px solid var(--line); color:var(--ink); padding:2px 9px; margin:0 0 0 8px;
  border-radius:20px; font-size:1rem; vertical-align:middle; }
.msg { padding:10px 14px; border-radius:10px; margin-bottom:12px; font-family: system-ui, sans-serif; }
.msg.ok { background:var(--okbg); color:var(--ok); }
.msg.bad { background:var(--badbg); color:var(--bad); }
ul { list-style:none; padding:0; margin:0; }
li { padding:12px 0; border-bottom:1px solid var(--line); display:flex; justify-content:space-between; gap:12px; }
li:last-child { border-bottom:0; }
li b a { color:var(--accent); text-decoration:none; }
.when { color:var(--muted); font-size:.75rem; font-family: system-ui, sans-serif; }
.actions { display:flex; align-items:flex-start; white-space:nowrap; font-family: system-ui, sans-serif; }
.actions a { color:var(--muted); font-size:.85rem; padding:2px 6px; text-decoration:none; }
.actions a:hover { color:var(--accent); }
h2 { font-size:1.1rem; margin:0 0 10px; }
mark { background:var(--mark); color:inherit; padding:0 2px; border-radius:3px; }
.stats { display:grid; grid-template-columns: repeat(4, 1fr); gap:10px; margin-bottom:20px; font-family: system-ui, sans-serif; }
.stat { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px; text-align:center; }
.stat strong { display:block; font-size:1.5rem; color:var(--accent); }
.stat span { font-size:.72rem; color:var(--muted); text-transform:uppercase; letter-spacing:.06em; }
.filter { display:flex; gap:8px; align-items:center; margin-bottom:12px; font-family: system-ui, sans-serif; font-size:.85rem; flex-wrap:wrap; }
.filter input[type=search] { flex:1; min-width:140px; padding:8px 12px; }
.filter button { margin:0; padding:8px 14px; }
.opt { display:block; border:1px solid var(--line); border-radius:10px; padding:10px 14px; margin:8px 0; cursor:pointer; font-family: system-ui, sans-serif; }
.opt:hover { border-color:var(--accent); }
.quote { font-size:1.2rem; margin:8px 0 16px; }
table { width:100%; border-collapse:collapse; font-family: system-ui, sans-serif; font-size:.92rem; }
td, th { text-align:left; padding:8px 6px; border-bottom:1px solid var(--line); }
td a { color:var(--accent); text-decoration:none; }
td.n { text-align:right; color:var(--muted); }
@media (max-width:520px) { .stats { grid-template-columns: repeat(2, 1fr); } .word { font-size:2.1rem; } }
"""

JS = """
document.addEventListener('click', function (ev) {
  var b = ev.target.closest('[data-speak]');
  if (!b) return;
  if (!('speechSynthesis' in window)) { alert('Speech is not supported in this browser.'); return; }
  var u = new SpeechSynthesisUtterance(b.dataset.speak);
  u.lang = 'en-US'; u.rate = 0.85;
  speechSynthesis.cancel(); speechSynthesis.speak(u);
});
"""


def layout(body, title="Word of the Day"):
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title><style>{CSS}</style></head>
<body><main>
  <header>
    <b>Word of the Day</b>
    <nav><a href="/">Today</a><a href="/words">Words</a><a href="/quiz">Quiz</a><a href="/export.csv">Export</a></nav>
  </header>
  {body}
</main><script>{JS}</script></body></html>"""


def msg_box(message, ok):
    return f'<div class="msg {"ok" if ok else "bad"}">{e(message)}</div>' if message else ""


def highlight(sentence, word):
    """Escape the sentence and wrap the target word in <mark>."""
    return re.sub(word_pattern(word), lambda m: f"<mark>{m.group(0)}</mark>",
                  e(sentence), flags=re.IGNORECASE)


def safe_back(value):
    return value if value and value.startswith("/") and not value.startswith("//") else "/"


def stats_html():
    s = get_stats()
    cells = [
        (s["streak"], "Day streak 🔥" if s["streak"] else "Day streak"),
        (s["total"], "Sentences"),
        (s["words"], "Words used"),
        (s["accuracy"], "Quiz score"),
    ]
    return '<div class="stats">' + "".join(
        f'<div class="stat"><strong>{v}</strong><span>{l}</span></div>' for v, l in cells
    ) + "</div>"


# ------------------------------------------------------------------- pages
def render_main(index, back, message=None, ok=False, draft="", q="", fav_only=False):
    word, phon, pos, definition, example = WORDS[index]
    today_index = word_of_the_day_index()

    sql, params = "SELECT * FROM sentences WHERE 1=1", []
    if q:
        sql += " AND (word LIKE ? OR sentence LIKE ?)"
        params += [f"%{q}%", f"%{q}%"]
    if fav_only:
        sql += " AND favorite = 1"
    sql += " ORDER BY id DESC"
    with db() as conn:
        rows = conn.execute(sql, params).fetchall()

    items = ""
    for r in rows:
        star = "★" if r["favorite"] else "☆"
        items += f"""<li>
          <div><b><a href="/?i={WORD_INDEX.get(r['word'], index)}">{e(r['word'])}</a></b> — {highlight(r['sentence'], r['word'])}
            <div class="when">{e(r['created_at'])}</div></div>
          <div class="actions">
            <form method="post" action="/fav"><input type="hidden" name="id" value="{r['id']}">
              <input type="hidden" name="back" value="{e(back)}"><button class="ghost" title="Favorite">{star}</button></form>
            <a href="/edit?id={r['id']}">edit</a>
            <form method="post" action="/delete" onsubmit="return confirm('Delete this sentence?')">
              <input type="hidden" name="id" value="{r['id']}"><input type="hidden" name="back" value="{e(back)}">
              <button class="ghost">delete</button></form>
          </div></li>"""
    if not items:
        items = '<p class="when">' + (
            "Nothing matches your filter." if (q or fav_only) else "No sentences yet. Write your first one above!"
        ) + "</p>"

    label = "Word of the day" if index == today_index else "Word"
    prev_i, next_i = (index - 1) % len(WORDS), (index + 1) % len(WORDS)
    today_link = "" if index == today_index else '<a href="/">★ Today\'s word</a>'

    body = f"""
  {stats_html()}
  <section class="card">
    <div class="when" style="text-transform:uppercase;letter-spacing:.1em">{label} · {index + 1} of {len(WORDS)}</div>
    <p class="word">{e(word)}</p>
    <button class="speak" data-speak="{e(word)}" title="Hear the word" type="button">🔊</button><br>
    <p class="phon">{e(phon)}</p>
    <p class="pos">{e(pos)}</p>
    <p>{e(definition)}</p>
    <p class="example">“{highlight(example, word)}”
      <button class="speak" data-speak="{e(example)}" title="Hear the example" type="button">🔊</button></p>
    <div class="nav"><a href="/?i={prev_i}">← Previous</a><a href="/?i={next_i}">Next →</a>
      <a href="/random">🎲 Random</a>{today_link}</div>
  </section>

  <section class="card">
    <h2>Use “{e(word)}” in your own sentence</h2>
    {msg_box(message, ok)}
    <form method="post" action="/submit">
      <input type="hidden" name="i" value="{index}">
      <textarea name="sentence" maxlength="{MAX_LEN}" placeholder="Write your sentence here…" required>{e(draft)}</textarea>
      <button type="submit">Check &amp; save</button>
    </form>
  </section>

  <section class="card">
    <h2>My sentences ({len(rows)})</h2>
    <form class="filter" method="get" action="/">
      <input type="hidden" name="i" value="{index}">
      <input type="search" name="q" value="{e(q)}" placeholder="Search words or sentences…">
      <label><input type="checkbox" name="fav" value="1" {"checked" if fav_only else ""}> ★ favorites</label>
      <button type="submit">Filter</button>
      {'<a href="/?i=' + str(index) + '" style="color:var(--muted)">clear</a>' if (q or fav_only) else ''}
    </form>
    <ul>{items}</ul>
  </section>"""
    return layout(body, f"{word} · Word of the Day")


def render_words():
    with db() as conn:
        counts = {r["word"]: r["n"] for r in conn.execute("SELECT word, COUNT(*) n FROM sentences GROUP BY word")}
    today_index = word_of_the_day_index()
    rows = ""
    for i, (word, phon, pos, definition, _) in enumerate(WORDS):
        n = counts.get(word, 0)
        mark = "✓" if n else ""
        today = " ★" if i == today_index else ""
        rows += (f'<tr><td><a href="/?i={i}">{e(word)}</a>{today}</td><td>{e(phon)}</td>'
                 f'<td>{e(pos)}</td><td class="n">{n if n else ""} {mark}</td></tr>')
    done = sum(1 for w in WORDS if counts.get(w[0]))
    body = f"""{stats_html()}
  <section class="card"><h2>All words — you've practiced {done} of {len(WORDS)}</h2>
    <table><tr><th>Word</th><th>Phonetic</th><th>Type</th><th style="text-align:right">Sentences</th></tr>{rows}</table>
  </section>"""
    return layout(body, "All words")


def render_quiz(result=None):
    """result=None -> new question. Otherwise a dict describing the answered question."""
    if result:
        idx = result["idx"]
        word, _, _, definition, example = WORDS[idx]
        msg = (f"Correct! It was “{word}”." if result["correct"]
               else f"Not quite. You chose “{result['choice']}”, but the answer is “{word}”.")
        body = f"""{stats_html()}
  <section class="card"><h2>Quiz</h2>
    {msg_box(msg, result["correct"])}
    <p class="quote">“{highlight(example, word)}”</p>
    <p><i>{e(word)}</i> — {e(definition)}</p>
    <a class="btn" href="/quiz">Next question →</a>
    <a class="btn" style="background:var(--bg);color:var(--ink);border:1px solid var(--line)" href="/?i={idx}">Write a sentence with it</a>
  </section>"""
        return layout(body, "Quiz")

    idx = random.randrange(len(WORDS))
    others = random.sample([i for i in range(len(WORDS)) if i != idx], 3)
    options = [idx] + others
    random.shuffle(options)
    word, _, pos, definition, example = WORDS[idx]
    blanked = re.sub(word_pattern(word), "_____", e(example), flags=re.IGNORECASE)
    radios = "".join(
        f'<label class="opt"><input type="radio" name="choice" value="{e(WORDS[o][0])}" required> {e(WORDS[o][0])}</label>'
        for o in options
    )
    body = f"""{stats_html()}
  <section class="card"><h2>Quiz: fill in the blank</h2>
    <p class="quote">“{blanked}”</p>
    <p class="when">Hint: ({e(pos)}) {e(definition)}</p>
    <form method="post" action="/quiz"><input type="hidden" name="i" value="{idx}">{radios}
      <button type="submit">Check answer</button></form>
  </section>"""
    return layout(body, "Quiz")


def render_edit(row, message=None, draft=None):
    text = row["sentence"] if draft is None else draft
    body = f"""<section class="card"><h2>Edit your sentence for “{e(row['word'])}”</h2>
    {msg_box(message, False)}
    <form method="post" action="/edit"><input type="hidden" name="id" value="{row['id']}">
      <textarea name="sentence" maxlength="{MAX_LEN}" required>{e(text)}</textarea>
      <button type="submit">Check &amp; save</button>
      <a href="/" style="margin-left:12px;color:var(--muted);font-family:system-ui">cancel</a>
    </form></section>"""
    return layout(body, "Edit sentence")


# ------------------------------------------------------------------ server
WORD_INDEX = {w[0]: i for i, w in enumerate(WORDS)}


def parse_index(value):
    try:
        i = int(value)
        return i if 0 <= i < len(WORDS) else word_of_the_day_index()
    except (TypeError, ValueError):
        return word_of_the_day_index()


class Handler(BaseHTTPRequestHandler):
    def send_body(self, body, status=200, ctype="text/html; charset=utf-8", extra=None):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, location):
        self.send_response(303)
        self.send_header("Location", location)
        self.end_headers()

    def read_form(self):
        length = int(self.headers.get("Content-Length", 0))
        return {k: v[0] for k, v in parse_qs(self.rfile.read(length).decode("utf-8")).items()}

    def not_found(self):
        self.send_body(layout("<section class='card'><h2>Page not found</h2><a href='/'>Home</a></section>"), 404)

    def get_row(self, raw_id):
        try:
            with db() as conn:
                return conn.execute("SELECT * FROM sentences WHERE id = ?", (int(raw_id),)).fetchone()
        except (TypeError, ValueError):
            return None

    # ---- GET
    def do_GET(self):
        url = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/":
            index = parse_index(query.get("i"))
            saved = "saved" in query
            self.send_body(render_main(
                index, back=self.path,
                message="Nice one! Your sentence was saved." if saved else None, ok=saved,
                q=query.get("q", "").strip(), fav_only=query.get("fav") == "1"))
        elif url.path == "/random":
            self.redirect(f"/?i={random.randrange(len(WORDS))}")
        elif url.path == "/words":
            self.send_body(render_words())
        elif url.path == "/quiz":
            self.send_body(render_quiz())
        elif url.path == "/edit":
            row = self.get_row(query.get("id"))
            self.send_body(render_edit(row)) if row else self.not_found()
        elif url.path == "/export.csv":
            with db() as conn:
                rows = conn.execute("SELECT word, sentence, favorite, created_at FROM sentences ORDER BY id").fetchall()
            out = io.StringIO()
            writer = csv.writer(out)
            writer.writerow(["word", "sentence", "favorite", "created_at"])
            for r in rows:
                writer.writerow([r["word"], r["sentence"], r["favorite"], r["created_at"]])
            self.send_body(out.getvalue(), ctype="text/csv; charset=utf-8",
                           extra={"Content-Disposition": 'attachment; filename="my-sentences.csv"'})
        else:
            self.not_found()

    # ---- POST
    def do_POST(self):
        form = self.read_form()
        path = self.path

        if path == "/submit":
            index = parse_index(form.get("i"))
            sentence = " ".join(form.get("sentence", "").split())  # tidy whitespace
            ok, message = check_sentence(sentence, WORDS[index][0])
            if ok:
                with db() as conn:
                    conn.execute("INSERT INTO sentences (word, sentence, created_at) VALUES (?, ?, ?)",
                                 (WORDS[index][0], sentence, now_str()))
                self.redirect(f"/?i={index}&saved=1")
            else:
                self.send_body(render_main(index, back=f"/?i={index}", message=message, ok=False, draft=sentence))

        elif path == "/delete":
            row = self.get_row(form.get("id"))
            if row:
                with db() as conn:
                    conn.execute("DELETE FROM sentences WHERE id = ?", (row["id"],))
            self.redirect(safe_back(form.get("back")))

        elif path == "/fav":
            row = self.get_row(form.get("id"))
            if row:
                with db() as conn:
                    conn.execute("UPDATE sentences SET favorite = 1 - favorite WHERE id = ?", (row["id"],))
            self.redirect(safe_back(form.get("back")))

        elif path == "/edit":
            row = self.get_row(form.get("id"))
            if not row:
                return self.not_found()
            sentence = " ".join(form.get("sentence", "").split())
            ok, message = check_sentence(sentence, row["word"], exclude_id=row["id"])
            if ok:
                with db() as conn:
                    conn.execute("UPDATE sentences SET sentence = ? WHERE id = ?", (sentence, row["id"]))
                self.redirect("/")
            else:
                self.send_body(render_edit(row, message, draft=sentence))

        elif path == "/quiz":
            idx = parse_index(form.get("i"))
            choice = form.get("choice", "")
            if choice not in WORD_INDEX:
                return self.redirect("/quiz")
            correct = choice == WORDS[idx][0]
            with db() as conn:
                conn.execute("INSERT INTO quiz_results (word, correct, created_at) VALUES (?, ?, ?)",
                             (WORDS[idx][0], int(correct), now_str()))
            self.send_body(render_quiz({"idx": idx, "choice": choice, "correct": correct}))

        else:
            self.not_found()

    def log_message(self, fmt, *args):  # quieter console
        print(f"{self.address_string()} - {fmt % args}")


if __name__ == "__main__":
    # sanity check for anyone who adds words: the example must contain the word
    for w in WORDS:
        assert contains_word(w[4], w[0]), f"Example for '{w[0]}' must contain the word itself"
    assert len(WORD_INDEX) == len(WORDS), "Duplicate word in WORDS"
    init_db()
    print(f"Word of the Day running at http://{HOST}:{PORT}  (Ctrl+C to stop)")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()