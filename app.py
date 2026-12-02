"""
Word of the Day & Mini-Sentence Builder  (v3)
---------------------------------------------
Zero Python dependencies: just Python 3 (standard library only).
The design uses Bootstrap 5, loaded from a CDN (needs an internet connection in your browser).
To work fully offline, put bootstrap.min.css and bootstrap.bundle.min.js in a folder called
"static" next to this file and they will be used automatically.

Run:   python3 app.py
Open:  http://127.0.0.1:8000

Features
  - Word of the day (+ prev / next / random), phonetics, pronunciation buttons
  - Write your own sentence; a checker confirms the word is used, then saves it
  - Gamification: XP, levels, daily goal, day streak, 14 badges
  - My sentences: search, favorites, edit, delete, export to CSV
  - Quiz: fill in the blank (earns XP)
  - Word index with your progress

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
from urllib.parse import parse_qs, parse_qsl, urlencode, urlparse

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
STATIC_DIR = Path(__file__).with_name("static")
BOOTSTRAP_CSS_CDN = "https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"
BOOTSTRAP_JS_CDN = "https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"
STATIC_FILES = {"bootstrap.min.css": "text/css", "bootstrap.bundle.min.js": "application/javascript"}

# ------------------------------------------------------------ gamification
DAILY_GOAL = 3                 # sentences per day
LONG_SENTENCE_WORDS = 12       # bonus XP for sentences this long
XP = {"sentence": 10, "long": 5, "new_word": 5, "goal": 20, "quiz": 5}
LEVEL_TITLES = ["Newcomer", "Learner", "Wordsmith", "Linguist", "Lexicographer", "Sage", "Maestro", "Legend"]

# key, icon, name, how to earn it
BADGES = [
    ("first_sentence", "✍️", "First Words", "Save your first sentence"),
    ("sentences_10", "📝", "Getting Going", "Save 10 sentences"),
    ("sentences_50", "📚", "Author", "Save 50 sentences"),
    ("words_10", "🧩", "Collector", "Use 10 different words"),
    ("words_25", "🗂️", "Lexicon", "Use 25 different words"),
    ("streak_3", "🔥", "On a Roll", "Reach a 3-day streak"),
    ("streak_7", "⚡", "Week Warrior", "Reach a 7-day streak"),
    ("streak_30", "🏆", "Unstoppable", "Reach a 30-day streak"),
    ("goal", "🎯", "Goal Getter", "Hit your daily goal"),
    ("storyteller", "📖", "Storyteller", "Write a sentence of 15+ words"),
    ("favorite", "⭐", "Curator", "Favorite a sentence"),
    ("quiz_5", "🧠", "Quiz Whiz", "Get 5 quiz answers right"),
    ("quiz_20", "🎓", "Quiz Master", "Get 20 quiz answers right"),
    ("level_5", "👑", "Rising Star", "Reach level 5"),
]
BADGE_INFO = {k: (icon, name, desc) for k, icon, name, desc in BADGES}


def level_for(xp):
    """Level n starts at 25*(n-1)*n XP: 0, 50, 150, 300, 500, ..."""
    level = 1
    while xp >= 25 * level * (level + 1):
        level += 1
    return level


def title_for(level):
    return LEVEL_TITLES[min(level - 1, len(LEVEL_TITLES) - 1)]


def level_info(xp):
    lvl = level_for(xp)
    start, end = 25 * (lvl - 1) * lvl, 25 * lvl * (lvl + 1)
    return {"level": lvl, "title": title_for(lvl), "xp": xp, "start": start, "end": end,
            "pct": int(100 * (xp - start) / (end - start)), "to_next": end - xp}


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
        # v3: XP history (kept separately so deleting a sentence never takes XP away) + earned badges
        conn.execute(
            """CREATE TABLE IF NOT EXISTS xp_log (
                   id INTEGER PRIMARY KEY AUTOINCREMENT,
                   points INTEGER NOT NULL,
                   reason TEXT NOT NULL,
                   note TEXT,
                   created_at TEXT NOT NULL
               )"""
        )
        conn.execute("CREATE TABLE IF NOT EXISTS badges (key TEXT PRIMARY KEY, earned_at TEXT NOT NULL)")

        # one-time backfill so existing users keep credit for what they already did
        if conn.execute("SELECT COUNT(*) FROM xp_log").fetchone()[0] == 0:
            seen = set()
            for r in conn.execute("SELECT word, sentence, created_at FROM sentences ORDER BY id").fetchall():
                conn.execute("INSERT INTO xp_log (points, reason, created_at) VALUES (?, 'sentence', ?)",
                             (XP["sentence"], r["created_at"]))
                if len(r["sentence"].split()) >= LONG_SENTENCE_WORDS:
                    conn.execute("INSERT INTO xp_log (points, reason, created_at) VALUES (?, 'long', ?)",
                                 (XP["long"], r["created_at"]))
                if r["word"] not in seen:
                    seen.add(r["word"])
                    conn.execute("INSERT INTO xp_log (points, reason, note, created_at) VALUES (?, 'new_word', ?, ?)",
                                 (XP["new_word"], r["word"], r["created_at"]))
            for r in conn.execute("SELECT created_at FROM quiz_results WHERE correct = 1").fetchall():
                conn.execute("INSERT INTO xp_log (points, reason, created_at) VALUES (?, 'quiz', ?)",
                             (XP["quiz"], r["created_at"]))


def add_xp(conn, reason, note=None):
    conn.execute("INSERT INTO xp_log (points, reason, note, created_at) VALUES (?, ?, ?, ?)",
                 (XP[reason], reason, note, now_str()))


def total_xp():
    with db() as conn:
        return conn.execute("SELECT COALESCE(SUM(points), 0) FROM xp_log").fetchone()[0]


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
    return True, ""


def get_stats():
    today = datetime.date.today()
    with db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM sentences").fetchone()[0]
        words = conn.execute("SELECT COUNT(DISTINCT word) FROM sentences").fetchone()[0]
        favs = conn.execute("SELECT COUNT(*) FROM sentences WHERE favorite = 1").fetchone()[0]
        today_n = conn.execute("SELECT COUNT(*) FROM sentences WHERE date(created_at) = ?",
                               (today.isoformat(),)).fetchone()[0]
        longest = conn.execute(
            "SELECT COALESCE(MAX(LENGTH(sentence) - LENGTH(REPLACE(sentence, ' ', '')) + 1), 0) FROM sentences"
        ).fetchone()[0]
        days = {datetime.date.fromisoformat(r[0])
                for r in conn.execute("SELECT DISTINCT date(created_at) FROM sentences") if r[0]}
        q_total = conn.execute("SELECT COUNT(*) FROM quiz_results").fetchone()[0]
        q_right = conn.execute("SELECT COUNT(*) FROM quiz_results WHERE correct = 1").fetchone()[0]
        xp = conn.execute("SELECT COALESCE(SUM(points), 0) FROM xp_log").fetchone()[0]
        goals = conn.execute("SELECT COUNT(*) FROM xp_log WHERE reason = 'goal'").fetchone()[0]
        badges = {r[0] for r in conn.execute("SELECT key FROM badges")}

    # streak = consecutive days with a sentence, ending today (or yesterday, so it isn't lost before you practice)
    day = today
    if day not in days:
        day -= datetime.timedelta(days=1)
    streak = 0
    while day in days:
        streak += 1
        day -= datetime.timedelta(days=1)

    return {"total": total, "words": words, "favs": favs, "today": today_n, "longest": longest,
            "streak": streak, "q_total": q_total, "q_right": q_right, "xp": xp, "goals": goals,
            "badges": badges,
            "accuracy": f"{round(100 * q_right / q_total)}%" if q_total else "–"}


def award_badges():
    """Unlock any newly earned badges. Returns the list of new badge keys."""
    s = get_stats()
    earned = {
        "first_sentence": s["total"] >= 1, "sentences_10": s["total"] >= 10, "sentences_50": s["total"] >= 50,
        "words_10": s["words"] >= 10, "words_25": s["words"] >= 25,
        "streak_3": s["streak"] >= 3, "streak_7": s["streak"] >= 7, "streak_30": s["streak"] >= 30,
        "goal": s["goals"] >= 1, "storyteller": s["longest"] >= 15, "favorite": s["favs"] >= 1,
        "quiz_5": s["q_right"] >= 5, "quiz_20": s["q_right"] >= 20, "level_5": level_for(s["xp"]) >= 5,
    }
    new = []
    with db() as conn:
        for key, *_ in BADGES:
            if earned[key] and key not in s["badges"]:
                conn.execute("INSERT OR IGNORE INTO badges (key, earned_at) VALUES (?, ?)", (key, now_str()))
                new.append(key)
    return new


def finish_reward(xp_before, goal=False):
    xp_after = total_xp()
    new_badges = award_badges()
    lvl_after = level_for(xp_after)
    return {"xp": xp_after - xp_before, "lvl": lvl_after if lvl_after > level_for(xp_before) else None,
            "badges": new_badges, "goal": goal}


def reward_sentence(word, sentence):
    """Save a sentence and hand out XP / badges. Returns a reward dict."""
    xp_before = total_xp()
    today = datetime.date.today().isoformat()
    goal_hit = False
    with db() as conn:
        conn.execute("INSERT INTO sentences (word, sentence, created_at) VALUES (?, ?, ?)",
                     (word, sentence, now_str()))
        add_xp(conn, "sentence")
        if len(sentence.split()) >= LONG_SENTENCE_WORDS:
            add_xp(conn, "long")
        if not conn.execute("SELECT 1 FROM xp_log WHERE reason = 'new_word' AND note = ?", (word,)).fetchone():
            add_xp(conn, "new_word", note=word)
        n_today = conn.execute("SELECT COUNT(*) FROM sentences WHERE date(created_at) = ?", (today,)).fetchone()[0]
        already = conn.execute("SELECT 1 FROM xp_log WHERE reason = 'goal' AND date(created_at) = ?",
                               (today,)).fetchone()
        if n_today >= DAILY_GOAL and not already:
            add_xp(conn, "goal")
            goal_hit = True
    return finish_reward(xp_before, goal_hit)


# --------------------------------------------------------------------- html
e = html.escape

CSS = """
:root {
  --bs-body-bg:#f4f7fe; --bs-body-color:#3b4660; --bs-primary:#6d8dfa; --bs-primary-rgb:109,141,250;
  --bs-link-color:#4f6df0; --bs-link-hover-color:#3f58cc; --soft:#e3e9f7;
}
body { background: linear-gradient(180deg,#f4f7fe 0%,#fcf6fb 100%) fixed; min-height:100vh; }
.app-nav { background:rgba(255,255,255,.88); backdrop-filter:blur(8px); border-bottom:1px solid var(--soft); }
.app-nav .brand { font-weight:700; color:#4f6df0; text-decoration:none; letter-spacing:.02em; }
.app-nav a.link { color:#55627f; text-decoration:none; font-weight:500; }
.app-nav a.link:hover { color:#4f6df0; }
.btn-primary { --bs-btn-bg:#6d8dfa; --bs-btn-border-color:#6d8dfa; --bs-btn-color:#fff;
  --bs-btn-hover-bg:#5a7bf0; --bs-btn-hover-border-color:#5a7bf0; --bs-btn-hover-color:#fff;
  --bs-btn-active-bg:#4f6df0; --bs-btn-active-border-color:#4f6df0; --bs-btn-active-color:#fff; }
.btn-soft { --bs-btn-bg:#fff; --bs-btn-border-color:var(--soft); --bs-btn-color:#4f6df0;
  --bs-btn-hover-bg:#eef2ff; --bs-btn-hover-border-color:#cdd8fb; --bs-btn-hover-color:#3f58cc;
  --bs-btn-active-bg:#e3eaff; --bs-btn-active-border-color:#cdd8fb; --bs-btn-active-color:#3f58cc; }
.card { border:1px solid var(--soft); border-radius:1.1rem; box-shadow:0 2px 12px rgba(80,100,160,.06); background:#fff; }
.hero { background:linear-gradient(135deg,#e8efff 0%,#fbeeff 55%,#fff3e3 100%); }
.word-title { font-family:Georgia,'Times New Roman',serif; font-size:clamp(2.6rem,6vw,4rem); line-height:1.05; }
.example-box { background:rgba(255,255,255,.75); border:1px solid rgba(109,141,250,.25); border-radius:.9rem; }
.speak { border:1px solid var(--soft); background:#fff; border-radius:2rem; padding:.1rem .6rem; font-size:1rem; vertical-align:middle; }
.speak:hover { background:#eef2ff; }
.xp-bar { height:.85rem; background:#e8edfb; border-radius:1rem; }
.xp-bar .progress-bar { background:linear-gradient(90deg,#6d8dfa,#a78bfa); border-radius:1rem; }
.goal-bar .progress-bar { background:linear-gradient(90deg,#34d399,#86efac); border-radius:1rem; }
.level-chip { width:3.2rem; height:3.2rem; border-radius:50%; display:flex; align-items:center; justify-content:center;
  font-weight:700; font-size:1.3rem; color:#fff; background:linear-gradient(135deg,#6d8dfa,#a78bfa); }
.stat-tile { background:#f7f9ff; border:1px solid var(--soft); border-radius:.9rem; padding:.6rem; text-align:center; }
.stat-tile strong { display:block; font-size:1.35rem; color:#4f6df0; }
.stat-tile span { font-size:.68rem; letter-spacing:.06em; text-transform:uppercase; color:#8590ab; }
.badge-tile { text-align:center; border:1px solid var(--soft); border-radius:.9rem; padding:.55rem .25rem; background:#fffdf5; height:100%; }
.badge-tile .ico { font-size:1.6rem; line-height:1.1; }
.badge-tile .nm { font-size:.68rem; font-weight:600; line-height:1.15; }
.badge-tile.locked { filter:grayscale(1); opacity:.4; background:#f7f9ff; }
mark { background:#fef3b0; color:inherit; padding:0 .15rem; border-radius:.25rem; }
.sentence-row { border-color:var(--soft) !important; }
.sentence-row .when { font-size:.72rem; color:#8590ab; }
textarea.form-control, input.form-control { border-color:var(--soft); background:#fbfcff; }
textarea.form-control:focus, input.form-control:focus { border-color:#9db2fb; box-shadow:0 0 0 .2rem rgba(109,141,250,.18); }
.table > :not(caption) > * > * { background:transparent; }
.quote { font-size:1.35rem; font-family:Georgia,serif; }
.list-group-item.opt { border-color:var(--soft); border-radius:.8rem !important; margin-bottom:.5rem; cursor:pointer; }
.list-group-item.opt:hover { background:#eef2ff; }
.alert { border-radius:.9rem; }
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


def asset(name, cdn):
    """Use a local copy of Bootstrap (./static/) if you put one there, otherwise the CDN."""
    return f"/static/{name}" if (STATIC_DIR / name).is_file() else cdn


def progress_bar(pct, wrapper_class="xp-bar"):
    return (f'<div class="progress {wrapper_class}" role="progressbar" aria-valuenow="{pct}" aria-valuemin="0" '
            f'aria-valuemax="100"><div class="progress-bar" style="width:{pct}%"></div></div>')


def side_html(s, lv):
    goal_pct = min(100, int(100 * s["today"] / DAILY_GOAL))
    goal_done = s["today"] >= DAILY_GOAL
    tiles = "".join(
        f'<div class="col-6"><div class="stat-tile"><strong>{v}</strong><span>{l}</span></div></div>'
        for v, l in [(s["total"], "Sentences"), (s["words"], "Words used"),
                     (s["favs"], "Favorites"), (s["accuracy"], "Quiz score")])
    badge_tiles = ""
    for key, icon, name, desc in BADGES:
        have = key in s["badges"]
        tip = f"{name}: {desc}" + ("" if have else " (locked)")
        badge_tiles += (f'<div class="col-4"><div class="badge-tile{"" if have else " locked"}" title="{e(tip)}">'
                        f'<div class="ico">{icon}</div><div class="nm">{e(name)}</div></div></div>')
    return f"""
  <div class="card mb-4"><div class="card-body">
    <div class="d-flex align-items-center gap-3 mb-3">
      <div class="level-chip">{lv['level']}</div>
      <div><div class="fw-semibold fs-5 lh-1">{e(lv['title'])}</div>
        <div class="small text-secondary">{lv['xp']} XP total</div></div>
    </div>
    {progress_bar(lv['pct'])}
    <div class="small text-secondary mt-2">{lv['to_next']} XP to level {lv['level'] + 1}</div>
  </div></div>

  <div class="card mb-4"><div class="card-body">
    <div class="d-flex justify-content-between align-items-center mb-2">
      <h2 class="h6 mb-0">🎯 Daily goal</h2>
      <span class="badge rounded-pill bg-success-subtle text-success-emphasis">{min(s['today'], DAILY_GOAL)}/{DAILY_GOAL}</span>
    </div>
    {progress_bar(goal_pct, "xp-bar goal-bar")}
    <div class="small text-secondary mt-2">{"✅ Goal complete! Come back tomorrow to keep your streak." if goal_done else f"Write {DAILY_GOAL - s['today']} more sentence(s) today for +{XP['goal']} XP."}</div>
    <div class="d-flex align-items-center gap-2 mt-3">
      <span class="fs-3 lh-1">🔥</span><div><div class="fw-semibold lh-1">{s['streak']}-day streak</div>
      <div class="small text-secondary">{"Keep it going!" if s['streak'] else "Write a sentence to start one"}</div></div>
    </div>
  </div></div>

  <div class="card mb-4"><div class="card-body"><div class="row g-2">{tiles}</div></div></div>

  <div class="card mb-4"><div class="card-body">
    <h2 class="h6 mb-3">🏅 Badges <span class="text-secondary fw-normal">({len(s['badges'])}/{len(BADGES)})</span></h2>
    <div class="row g-2">{badge_tiles}</div>
  </div></div>

  <div class="card mb-4"><div class="card-body">
    <details><summary class="fw-semibold">How to earn XP</summary>
      <ul class="small text-secondary mt-2 mb-0 ps-3">
        <li>Save a sentence: <b>+{XP['sentence']}</b></li>
        <li>First sentence with a new word: <b>+{XP['new_word']}</b></li>
        <li>Sentence of {LONG_SENTENCE_WORDS}+ words: <b>+{XP['long']}</b></li>
        <li>Reach the daily goal: <b>+{XP['goal']}</b></li>
        <li>Right quiz answer: <b>+{XP['quiz']}</b></li>
      </ul></details>
  </div></div>"""


def layout(body, title="Word of the Day", side=True):
    s = get_stats()
    lv = level_info(s["xp"])
    css, js = asset("bootstrap.min.css", BOOTSTRAP_CSS_CDN), asset("bootstrap.bundle.min.js", BOOTSTRAP_JS_CDN)
    main_cls, aside = "col-12", ""
    if side:
        main_cls = "col-lg-8 col-xl-9"
        aside = f'<aside class="col-lg-4 col-xl-3">{side_html(s, lv)}</aside>'
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<link rel="stylesheet" href="{css}">
<style>{CSS}</style></head>
<body>
<nav class="app-nav sticky-top py-2"><div class="container-fluid px-3 px-lg-5 d-flex flex-wrap align-items-center gap-3">
  <a class="brand fs-5 me-auto" href="/">📖 Word of the Day</a>
  <div class="d-flex flex-wrap gap-3"><a class="link" href="/">Today</a><a class="link" href="/words">Words</a>
    <a class="link" href="/quiz">Quiz</a><a class="link" href="/export.csv">Export</a></div>
  <span class="badge rounded-pill bg-primary-subtle text-primary-emphasis fs-6 fw-semibold">Lv {lv['level']} · {lv['xp']} XP · 🔥 {s['streak']}</span>
</div></nav>
<main class="container-fluid px-3 px-lg-5 py-4"><div class="row g-4">
  <section class="{main_cls}">{body}</section>{aside}
</div></main>
<script src="{js}"></script><script>{JS}</script></body></html>"""


def alert(message, kind="danger"):
    return f'<div class="alert alert-{kind}" role="alert">{e(message)}</div>' if message else ""


def celebrate(head, xp=0, lvl=None, badge_keys=(), goal=False):
    bits = []
    if xp:
        bits.append(f'<span class="badge rounded-pill bg-warning-subtle text-warning-emphasis border border-warning-subtle fs-6">+{xp} XP</span>')
    if goal:
        bits.append(f"🎯 Daily goal reached! (+{XP['goal']} XP bonus included)")
    if lvl:
        bits.append(f"⬆️ <b>Level up!</b> You are now level {lvl}: {e(title_for(lvl))}")
    for k in badge_keys:
        icon, name, desc = BADGE_INFO[k]
        bits.append(f"🏅 New badge: {icon} <b>{e(name)}</b> — {e(desc)}")
    extra = "".join(f'<div class="mt-1">{b}</div>' for b in bits)
    return (f'<div class="alert alert-success alert-dismissible fade show" role="alert">'
            f'<div class="fw-semibold">{e(head)}</div>{extra}'
            f'<button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button></div>')


def celebrate_from_query(query):
    """Rebuild the reward banner from the flags set in the redirect URL."""
    def num(key):
        try:
            return int(query.get(key, 0))
        except ValueError:
            return 0
    keys = [k for k in query.get("badges", "").split(",") if k in BADGE_INFO]
    if "saved" in query:
        return celebrate("Nice one! Your sentence was saved.", num("xp"), num("lvl") or None, keys, query.get("goal") == "1")
    if keys:
        return celebrate("Badge unlocked!", 0, None, keys)
    return ""


def highlight(sentence, word):
    """Escape the sentence and wrap the target word in <mark>."""
    return re.sub(word_pattern(word), lambda m: f"<mark>{m.group(0)}</mark>", e(sentence), flags=re.IGNORECASE)


REWARD_KEYS = {"saved", "xp", "lvl", "badges", "goal"}


def clean_back(path):
    """Current URL without the one-time reward flags."""
    u = urlparse(path)
    kept = [(k, v) for k, v in parse_qsl(u.query) if k not in REWARD_KEYS]
    return u.path + ("?" + urlencode(kept) if kept else "")


def safe_back(value):
    return value if value and value.startswith("/") and not value.startswith("//") else "/"


# ------------------------------------------------------------------- pages
def render_main(index, back, banner="", error="", draft="", q="", fav_only=False):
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
        items += f"""<li class="list-group-item sentence-row px-0 d-flex justify-content-between gap-3">
          <div><a class="fw-semibold text-decoration-none" href="/?i={WORD_INDEX.get(r['word'], index)}">{e(r['word'])}</a>
            — {highlight(r['sentence'], r['word'])}<div class="when">{e(r['created_at'])}</div></div>
          <div class="d-flex align-items-start gap-1 flex-shrink-0">
            <form method="post" action="/fav"><input type="hidden" name="id" value="{r['id']}">
              <input type="hidden" name="back" value="{e(back)}">
              <button class="btn btn-sm btn-soft" title="Favorite">{star}</button></form>
            <a class="btn btn-sm btn-soft" href="/edit?id={r['id']}">Edit</a>
            <form method="post" action="/delete" onsubmit="return confirm('Delete this sentence?')">
              <input type="hidden" name="id" value="{r['id']}"><input type="hidden" name="back" value="{e(back)}">
              <button class="btn btn-sm btn-soft text-danger">✕</button></form>
          </div></li>"""
    if not items:
        items = '<li class="list-group-item px-0 text-secondary">' + (
            "Nothing matches your filter." if (q or fav_only) else "No sentences yet. Write your first one!") + "</li>"

    label = "Word of the day" if index == today_index else "Word"
    prev_i, next_i = (index - 1) % len(WORDS), (index + 1) % len(WORDS)
    today_btn = "" if index == today_index else '<a class="btn btn-sm btn-soft" href="/">★ Today\'s word</a>'
    clear = f'<a class="btn btn-sm btn-link text-secondary" href="/?i={index}">clear</a>' if (q or fav_only) else ""

    body = f"""
  {banner}
  <div class="card hero border-0 mb-4"><div class="card-body p-4 p-lg-5"><div class="row g-4 align-items-center">
    <div class="col-md-7">
      <div class="text-uppercase small text-secondary fw-semibold mb-2">{label} · {index + 1} of {len(WORDS)}</div>
      <h1 class="word-title mb-1">{e(word)} <button class="speak" data-speak="{e(word)}" title="Hear the word" type="button">🔊</button></h1>
      <div class="text-secondary fs-5">{e(phon)}</div>
      <div class="text-primary fst-italic mt-3">{e(pos)}</div>
      <p class="fs-5 mb-0">{e(definition)}</p>
    </div>
    <div class="col-md-5">
      <div class="example-box p-3">
        <div class="small text-secondary fw-semibold mb-1">EXAMPLE</div>
        “{highlight(example, word)}”
        <button class="speak ms-1" data-speak="{e(example)}" title="Hear the example" type="button">🔊</button>
      </div>
      <div class="d-flex flex-wrap gap-2 mt-3">
        <a class="btn btn-sm btn-soft" href="/?i={prev_i}">← Previous</a>
        <a class="btn btn-sm btn-soft" href="/?i={next_i}">Next →</a>
        <a class="btn btn-sm btn-soft" href="/random">🎲 Random</a>{today_btn}
      </div>
    </div>
  </div></div></div>

  <div class="row g-4">
    <div class="col-xl-5"><div class="card h-100"><div class="card-body">
      <h2 class="h5">✍️ Use “{e(word)}” in your own sentence</h2>
      <p class="small text-secondary">+{XP['sentence']} XP per sentence · +{XP['new_word']} for a new word · +{XP['long']} for {LONG_SENTENCE_WORDS}+ words</p>
      {alert(error)}
      <form method="post" action="/submit">
        <input type="hidden" name="i" value="{index}">
        <textarea class="form-control mb-3" name="sentence" rows="5" maxlength="{MAX_LEN}" placeholder="Write your sentence here…" required>{e(draft)}</textarea>
        <button class="btn btn-primary px-4" type="submit">Check &amp; save</button>
      </form>
    </div></div></div>

    <div class="col-xl-7"><div class="card h-100"><div class="card-body">
      <h2 class="h5 mb-3">My sentences <span class="badge rounded-pill bg-primary-subtle text-primary-emphasis">{len(rows)}</span></h2>
      <form class="d-flex flex-wrap gap-2 align-items-center mb-2" method="get" action="/">
        <input type="hidden" name="i" value="{index}">
        <input class="form-control form-control-sm w-auto flex-grow-1" type="search" name="q" value="{e(q)}" placeholder="Search words or sentences…">
        <div class="form-check mb-0"><input class="form-check-input" type="checkbox" name="fav" value="1" id="fav" {"checked" if fav_only else ""}>
          <label class="form-check-label small" for="fav">★ favorites</label></div>
        <button class="btn btn-sm btn-primary" type="submit">Filter</button>{clear}
      </form>
      <ul class="list-group list-group-flush">{items}</ul>
    </div></div></div>
  </div>"""
    return layout(body, f"{word} · Word of the Day")


def render_words():
    with db() as conn:
        counts = {r["word"]: r["n"] for r in conn.execute("SELECT word, COUNT(*) n FROM sentences GROUP BY word")}
    today_index = word_of_the_day_index()
    rows = ""
    for i, (word, phon, pos, definition, _) in enumerate(WORDS):
        n = counts.get(word, 0)
        status = (f'<span class="badge rounded-pill bg-success-subtle text-success-emphasis">✓ {n}</span>' if n
                  else '<span class="text-secondary small">–</span>')
        star = " ★" if i == today_index else ""
        rows += (f'<tr><td class="text-secondary">{i + 1}</td><td><a class="fw-semibold text-decoration-none" href="/?i={i}">{e(word)}</a>{star}</td>'
                 f'<td class="text-secondary">{e(phon)}</td><td class="fst-italic">{e(pos)}</td>'
                 f'<td class="d-none d-md-table-cell">{e(definition)}</td><td class="text-end">{status}</td></tr>')
    done = sum(1 for w in WORDS if counts.get(w[0]))
    pct = int(100 * done / len(WORDS))
    body = f"""<div class="card"><div class="card-body">
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-3 mb-3">
      <h1 class="h4 mb-0">All words</h1>
      <div style="min-width:240px" class="flex-grow-1 flex-md-grow-0">
        <div class="small text-secondary mb-1">You've practiced {done} of {len(WORDS)} words</div>{progress_bar(pct)}</div>
    </div>
    <div class="table-responsive"><table class="table table-hover align-middle mb-0">
      <thead><tr><th>#</th><th>Word</th><th>Phonetic</th><th>Type</th><th class="d-none d-md-table-cell">Definition</th><th class="text-end">Sentences</th></tr></thead>
      <tbody>{rows}</tbody></table></div>
  </div></div>"""
    return layout(body, "All words")


def render_quiz(result=None):
    """result=None -> new question. Otherwise a dict describing the answered question."""
    if result:
        idx = result["idx"]
        word, _, _, definition, example = WORDS[idx]
        if result["correct"]:
            r = result["reward"]
            banner = celebrate(f"Correct! It was “{word}”.", r["xp"], r["lvl"], r["badges"])
        else:
            banner = alert(f"Not quite. You chose “{result['choice']}”, but the answer is “{word}”.")
            if result["reward"]["badges"]:
                banner += celebrate("Badge unlocked!", 0, None, result["reward"]["badges"])
        body = f"""{banner}<div class="card"><div class="card-body p-4">
    <h1 class="h4 mb-3">🧠 Quiz</h1>
    <p class="quote">“{highlight(example, word)}”</p>
    <p><i>{e(word)}</i> — {e(definition)}</p>
    <a class="btn btn-primary" href="/quiz">Next question →</a>
    <a class="btn btn-soft" href="/?i={idx}">Write a sentence with it</a>
  </div></div>"""
        return layout(body, "Quiz")

    idx = random.randrange(len(WORDS))
    options = [idx] + random.sample([i for i in range(len(WORDS)) if i != idx], 3)
    random.shuffle(options)
    word, _, pos, definition, example = WORDS[idx]
    blanked = re.sub(word_pattern(word), "_____", e(example), flags=re.IGNORECASE)
    radios = "".join(
        f'<label class="list-group-item opt"><input class="form-check-input me-2" type="radio" name="choice" '
        f'value="{e(WORDS[o][0])}" required> {e(WORDS[o][0])}</label>' for o in options)
    body = f"""<div class="card"><div class="card-body p-4">
    <h1 class="h4 mb-1">🧠 Quiz: fill in the blank</h1>
    <p class="small text-secondary">+{XP['quiz']} XP for each correct answer</p>
    <p class="quote">“{blanked}”</p>
    <p class="text-secondary">Hint: ({e(pos)}) {e(definition)}</p>
    <form method="post" action="/quiz"><input type="hidden" name="i" value="{idx}">
      <div class="list-group list-group-flush mb-3">{radios}</div>
      <button class="btn btn-primary px-4" type="submit">Check answer</button></form>
  </div></div>"""
    return layout(body, "Quiz")


def render_edit(row, error="", draft=None):
    text = row["sentence"] if draft is None else draft
    body = f"""<div class="row justify-content-center"><div class="col-lg-8 col-xl-6"><div class="card"><div class="card-body p-4">
    <h1 class="h5">Edit your sentence for “{e(row['word'])}”</h1>
    {alert(error)}
    <form method="post" action="/edit"><input type="hidden" name="id" value="{row['id']}">
      <textarea class="form-control mb-3" name="sentence" rows="4" maxlength="{MAX_LEN}" required>{e(text)}</textarea>
      <button class="btn btn-primary" type="submit">Check &amp; save</button>
      <a class="btn btn-soft" href="/">Cancel</a>
    </form></div></div></div></div>"""
    return layout(body, "Edit sentence", side=False)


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
        data = body if isinstance(body, bytes) else body.encode("utf-8")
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
        self.send_body(layout("<div class='card'><div class='card-body'><h1 class='h4'>Page not found</h1>"
                              "<a href='/'>Back home</a></div></div>", side=False), 404)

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
            self.send_body(render_main(index, back=clean_back(self.path), banner=celebrate_from_query(query),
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
        elif url.path.startswith("/static/") and url.path[8:] in STATIC_FILES and (STATIC_DIR / url.path[8:]).is_file():
            name = url.path[8:]
            self.send_body((STATIC_DIR / name).read_bytes(), ctype=STATIC_FILES[name],
                           extra={"Cache-Control": "max-age=86400"})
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
            word = WORDS[index][0]
            sentence = " ".join(form.get("sentence", "").split())  # tidy whitespace
            ok, error = check_sentence(sentence, word)
            if ok:
                r = reward_sentence(word, sentence)
                params = {"i": index, "saved": 1, "xp": r["xp"]}
                if r["lvl"]:
                    params["lvl"] = r["lvl"]
                if r["goal"]:
                    params["goal"] = 1
                if r["badges"]:
                    params["badges"] = ",".join(r["badges"])
                self.redirect("/?" + urlencode(params, safe=","))
            else:
                self.send_body(render_main(index, back=f"/?i={index}", error=error, draft=sentence))

        elif path == "/delete":
            row = self.get_row(form.get("id"))
            if row:
                with db() as conn:
                    conn.execute("DELETE FROM sentences WHERE id = ?", (row["id"],))
            self.redirect(safe_back(form.get("back")))

        elif path == "/fav":
            row = self.get_row(form.get("id"))
            back = safe_back(form.get("back"))
            if row:
                with db() as conn:
                    conn.execute("UPDATE sentences SET favorite = 1 - favorite WHERE id = ?", (row["id"],))
                new = award_badges()
                if new:
                    back += ("&" if "?" in back else "?") + "badges=" + ",".join(new)
            self.redirect(back)

        elif path == "/edit":
            row = self.get_row(form.get("id"))
            if not row:
                return self.not_found()
            sentence = " ".join(form.get("sentence", "").split())
            ok, error = check_sentence(sentence, row["word"], exclude_id=row["id"])
            if ok:
                with db() as conn:
                    conn.execute("UPDATE sentences SET sentence = ? WHERE id = ?", (sentence, row["id"]))
                self.redirect("/")
            else:
                self.send_body(render_edit(row, error, draft=sentence))

        elif path == "/quiz":
            idx = parse_index(form.get("i"))
            choice = form.get("choice", "")
            if choice not in WORD_INDEX:
                return self.redirect("/quiz")
            correct = choice == WORDS[idx][0]
            xp_before = total_xp()
            with db() as conn:
                conn.execute("INSERT INTO quiz_results (word, correct, created_at) VALUES (?, ?, ?)",
                             (WORDS[idx][0], int(correct), now_str()))
                if correct:
                    add_xp(conn, "quiz", note=WORDS[idx][0])
            reward = finish_reward(xp_before)
            self.send_body(render_quiz({"idx": idx, "choice": choice, "correct": correct, "reward": reward}))

        else:
            self.not_found()

    def log_message(self, fmt, *args):  # quieter console
        print(f"{self.address_string()} - {fmt % args}")


if __name__ == "__main__":
    # sanity checks for anyone who adds words: the example must contain the word, and words must be unique
    for w in WORDS:
        assert contains_word(w[4], w[0]), f"Example for '{w[0]}' must contain the word itself"
    assert len(WORD_INDEX) == len(WORDS), "Duplicate word in WORDS"
    init_db()
    award_badges()  # quietly unlock badges for anything you already achieved
    print(f"Word of the Day running at http://{HOST}:{PORT}  (Ctrl+C to stop)")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()