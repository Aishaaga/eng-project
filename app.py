"""
Word of the Day & Mini-Sentence Builder
---------------------------------------
Zero dependencies: just Python 3 (standard library only).

Run:   python3 app.py
Open:  http://127.0.0.1:8000

Sentences are saved in a local SQLite file (sentences.db) created next to this script.
"""

import datetime
import html
import random
import re
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

DB_PATH = Path(__file__).with_name("sentences.db")
HOST, PORT = "127.0.0.1", 8000

# ---------------------------------------------------------------- word list
# (word, phonetic, part of speech, definition, example)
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
]


def word_of_the_day_index(today=None):
    today = today or datetime.date.today()
    return today.toordinal() % len(WORDS)


# ----------------------------------------------------------------- database
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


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


# ------------------------------------------------------------- the "script"
def contains_word(sentence, word):
    """True if `word` appears as a whole word (simple endings like -s, -ed, -ing allowed)."""
    pattern = r"\b" + re.escape(word) + r"(?:s|es|ed|d|ing|ly|ness)?\b"
    return re.search(pattern, sentence, re.IGNORECASE) is not None


def check_sentence(sentence, word):
    """Returns (ok, message)."""
    if len(sentence.split()) < 4:
        return False, "Write a full sentence (at least 4 words)."
    if not contains_word(sentence, word):
        return False, f"Your sentence doesn't include the word “{word}”. Try again!"
    return True, "Nice one! Your sentence was saved."


# --------------------------------------------------------------------- page
CSS = """
:root { --bg:#faf7f2; --card:#fff; --ink:#2b2b2b; --muted:#777; --accent:#c2410c; --ok:#15803d; --bad:#b91c1c; }
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--ink); font-family: Georgia, 'Times New Roman', serif; line-height:1.5; }
main { max-width:680px; margin:0 auto; padding:32px 20px 64px; }
h1 { font-size:1rem; letter-spacing:.12em; text-transform:uppercase; color:var(--muted); font-weight:normal; margin:0 0 20px; }
.card { background:var(--card); border:1px solid #e7e0d6; border-radius:14px; padding:28px; margin-bottom:24px; }
.word { font-size:2.6rem; margin:0; }
.phon { color:var(--muted); font-family: system-ui, sans-serif; margin:4px 0 0; }
.pos { font-style:italic; color:var(--accent); margin:14px 0 4px; }
.example { color:var(--muted); border-left:3px solid #e7e0d6; padding-left:12px; margin-top:14px; }
.nav { margin-top:18px; font-family: system-ui, sans-serif; font-size:.9rem; }
.nav a { color:var(--accent); margin-right:16px; }
textarea { width:100%; min-height:90px; padding:12px; font:inherit; border:1px solid #d6cdbf; border-radius:10px; resize:vertical; }
button { font:inherit; font-family: system-ui, sans-serif; background:var(--accent); color:#fff; border:0; border-radius:10px; padding:10px 18px; cursor:pointer; margin-top:10px; }
button.link { background:none; color:var(--muted); padding:0; margin:0; font-size:.8rem; text-decoration:underline; }
.msg { padding:10px 14px; border-radius:10px; margin-bottom:12px; font-family: system-ui, sans-serif; }
.msg.ok { background:#dcfce7; color:var(--ok); }
.msg.bad { background:#fee2e2; color:var(--bad); }
ul { list-style:none; padding:0; margin:0; }
li { padding:12px 0; border-bottom:1px solid #eee7dc; display:flex; justify-content:space-between; gap:12px; }
li:last-child { border-bottom:0; }
li b { color:var(--accent); }
.when { color:var(--muted); font-size:.75rem; font-family: system-ui, sans-serif; }
h2 { font-size:1.1rem; margin:0 0 8px; }
"""


def render_page(index, message=None, ok=False, draft=""):
    word, phon, pos, definition, example = WORDS[index]
    e = html.escape
    today_index = word_of_the_day_index()

    with db() as conn:
        rows = conn.execute(
            "SELECT id, word, sentence, created_at FROM sentences ORDER BY id DESC"
        ).fetchall()

    msg_html = ""
    if message:
        msg_html = f'<div class="msg {"ok" if ok else "bad"}">{e(message)}</div>'

    items = "".join(
        f"""<li>
              <div><b>{e(r['word'])}</b> — {e(r['sentence'])}<div class="when">{e(r['created_at'])}</div></div>
              <form method="post" action="/delete">
                <input type="hidden" name="id" value="{r['id']}">
                <input type="hidden" name="i" value="{index}">
                <button class="link" type="submit">delete</button>
              </form>
            </li>"""
        for r in rows
    ) or '<p class="when">No sentences yet. Write your first one above!</p>'

    today_link = "" if index == today_index else '<a href="/">← Today\'s word</a>'
    label = "Word of the day" if index == today_index else "Word"

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Word of the Day</title><style>{CSS}</style></head>
<body><main>
  <h1>{label}</h1>
  <section class="card">
    <p class="word">{e(word)}</p>
    <p class="phon">{e(phon)}</p>
    <p class="pos">{e(pos)}</p>
    <p>{e(definition)}</p>
    <p class="example">“{e(example)}”</p>
    <div class="nav">{today_link}<a href="/random">🎲 Another word</a></div>
  </section>

  <section class="card">
    <h2>Use “{e(word)}” in your own sentence</h2>
    {msg_html}
    <form method="post" action="/submit">
      <input type="hidden" name="i" value="{index}">
      <textarea name="sentence" placeholder="Write your sentence here…" required>{e(draft)}</textarea>
      <button type="submit">Check &amp; save</button>
    </form>
  </section>

  <section class="card">
    <h2>My sentences ({len(rows)})</h2>
    <ul>{items}</ul>
  </section>
</main></body></html>"""


# ------------------------------------------------------------------ server
def parse_index(value):
    try:
        i = int(value)
        return i if 0 <= i < len(WORDS) else word_of_the_day_index()
    except (TypeError, ValueError):
        return word_of_the_day_index()


class Handler(BaseHTTPRequestHandler):
    def send_html(self, body, status=200):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, location):
        self.send_response(303)
        self.send_header("Location", location)
        self.end_headers()

    def read_form(self):
        length = int(self.headers.get("Content-Length", 0))
        return {k: v[0] for k, v in parse_qs(self.rfile.read(length).decode("utf-8")).items()}

    def do_GET(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == "/":
            index = parse_index(query.get("i", [None])[0])
            saved = "saved" in query
            self.send_html(render_page(index, "Nice one! Your sentence was saved." if saved else None, ok=saved))
        elif url.path == "/random":
            self.redirect(f"/?i={random.randrange(len(WORDS))}")
        else:
            self.send_html("<h1>404</h1><a href='/'>Home</a>", 404)

    def do_POST(self):
        form = self.read_form()
        index = parse_index(form.get("i"))
        if self.path == "/submit":
            sentence = form.get("sentence", "").strip()
            ok, message = check_sentence(sentence, WORDS[index][0])
            if ok:
                with db() as conn:
                    conn.execute(
                        "INSERT INTO sentences (word, sentence) VALUES (?, ?)",
                        (WORDS[index][0], sentence),
                    )
                self.redirect(f"/?i={index}&saved=1")
            else:
                self.send_html(render_page(index, message, ok=False, draft=sentence))
        elif self.path == "/delete":
            try:
                with db() as conn:
                    conn.execute("DELETE FROM sentences WHERE id = ?", (int(form.get("id", "")),))
            except ValueError:
                pass
            self.redirect(f"/?i={index}")
        else:
            self.send_html("<h1>404</h1>", 404)

    def log_message(self, fmt, *args):  # quieter console
        print(f"{self.address_string()} - {fmt % args}")


if __name__ == "__main__":
    init_db()
    print(f"Word of the Day running at http://{HOST}:{PORT}  (Ctrl+C to stop)")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()