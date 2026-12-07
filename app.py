"""AstroArchive: a small Flask + SQLite learning site."""

from contextlib import contextmanager
from functools import wraps
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3

from flask import Flask, jsonify, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash


BASE_DIR = Path(__file__).resolve().parent

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("APP_SECRET") or secrets.token_hex(32)
app.config["DATABASE_PATH"] = os.environ.get(
    "DATABASE_PATH", str(BASE_DIR / "instance" / "astroarchive.db")
)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.environ.get("COOKIE_SECURE", "").lower() == "true"


# The first release uses a small, fixed library of reviewed learning topics.
# This keeps the project easy to explain and means no external API is needed.
TOPICS = [
    {
        "slug": "solar-system",
        "title": "Our Solar System",
        "category": "Astronomy",
        "level": "Beginner",
        "read_time": "4 min",
        "summary": "Meet the Sun, eight planets, and the smaller worlds that travel with them.",
        "key_idea": "The Sun's gravity keeps the planets and many smaller bodies in orbit.",
        "paragraphs": [
            "Our solar system is the Sun and everything held near it by gravity: eight planets, their moons, dwarf planets, asteroids, and comets. The Sun is a star at the center of this system.",
            "Planets travel around the Sun in paths called orbits. The planets are not all the same: some are rocky, while others are much larger worlds made mostly of gas or ice.",
        ],
        "resources": [
            {"label": "NASA: Solar System Facts", "url": "https://science.nasa.gov/solar-system/solar-system-facts/"},
            {"label": "NASA: Planetary Systems", "url": "https://science.nasa.gov/universe/stars/planetary-system/"},
        ],
    },
    {
        "slug": "stars",
        "title": "How Stars Shine",
        "category": "Astronomy",
        "level": "Beginner",
        "read_time": "5 min",
        "summary": "A star is a hot ball of gas that releases energy from its core.",
        "key_idea": "In most stars, nuclear fusion in the core releases energy and light.",
        "paragraphs": [
            "Stars form when gravity gathers gas and dust into a dense region. As the center becomes hot and compressed enough, hydrogen nuclei begin to fuse into helium and release energy.",
            "A star's mass affects how quickly it uses its fuel and how it changes over time. Our Sun is a star. It is currently in a long, stable stage of its life.",
        ],
        "resources": [
            {"label": "NASA: Stars", "url": "https://science.nasa.gov/universe/stars/"},
            {"label": "NASA: Star Life Cycle", "url": "https://science.nasa.gov/mission/webb/star-lifecycle/"},
        ],
    },
    {
        "slug": "gravity",
        "title": "Gravity and Orbits",
        "category": "Physics",
        "level": "Beginner",
        "read_time": "4 min",
        "summary": "Gravity connects falling objects on Earth to the motion of planets and stars.",
        "key_idea": "Gravity acts between objects with mass, and it shapes the motion of worlds.",
        "paragraphs": [
            "Gravity is an attraction between objects that have mass. Earth pulls objects toward its center, and the same kind of attraction helps keep the Moon near Earth and Earth near the Sun.",
            "An orbit is a continuing fall around another object. In a simple Newtonian model, gravity changes an object's direction while its forward motion carries it along its path. Einstein's theory describes gravity more deeply as the curvature of space-time.",
        ],
        "resources": [
            {"label": "NASA Space Place: What Is Gravity?", "url": "https://spaceplace.nasa.gov/what-is-gravity/en/"},
            {"label": "NASA: The Four Fundamental Forces", "url": "https://science.nasa.gov/universe/overview/forces/"},
        ],
    },
    {
        "slug": "black-holes",
        "title": "Black Holes",
        "category": "Astrophysics",
        "level": "Beginner",
        "read_time": "5 min",
        "summary": "Explore regions where matter is compressed so densely that light cannot escape from within a boundary.",
        "key_idea": "Astronomers find black holes by measuring their effects on nearby matter and light.",
        "paragraphs": [
            "A black hole is a region where matter is packed into a very small volume. Its event horizon marks the boundary beyond which nothing, including light, can escape to a distant observer.",
            "Black holes are not cosmic vacuum cleaners. Far away, their gravity acts like the gravity of any other object with the same mass. Astronomers can find them by studying nearby stars, hot gas, or the way their gravity bends light.",
        ],
        "resources": [
            {"label": "NASA: Black Holes", "url": "https://science.nasa.gov/universe/black-holes/"},
            {"label": "NASA: How Do We Know There Are Black Holes?", "url": "https://science.nasa.gov/mission/webb/science-overview/science-explainers/how-do-we-know-there-are-black-holes/"},
        ],
    },
    {
        "slug": "light",
        "title": "Light from Space",
        "category": "Physics",
        "level": "Beginner",
        "read_time": "4 min",
        "summary": "Light carries information that helps us learn what distant objects are made of and how they move.",
        "key_idea": "Telescopes collect different kinds of light, not only the light our eyes can see.",
        "paragraphs": [
            "Visible light is one part of a broader family called the electromagnetic spectrum. Radio waves, infrared, visible light, ultraviolet, X-rays, and gamma rays have different wavelengths and energies.",
            "A spectrum spreads light into its component wavelengths. Patterns in a spectrum can reveal an object's temperature, chemical ingredients, and motion. Because Earth's atmosphere blocks some wavelengths, astronomers use space telescopes for many observations.",
        ],
        "resources": [
            {"label": "NASA: The Electromagnetic Spectrum", "url": "https://science.nasa.gov/ems/"},
            {"label": "NASA: Black Holes and Light", "url": "https://science.nasa.gov/universe/black-holes/"},
        ],
    },
    {
        "slug": "quantum-basics",
        "title": "Quantum Ideas",
        "category": "Fundamental Physics",
        "level": "Getting curious",
        "read_time": "5 min",
        "summary": "A gentle introduction to how scientists describe very small things such as atoms and photons.",
        "key_idea": "Quantum physics predicts measurement outcomes using probabilities at very small scales.",
        "paragraphs": [
            "Quantum physics is the framework scientists use to describe matter and light at very small scales. Its predictions often differ from the everyday rules we use for large objects.",
            "A quantum state can combine possible outcomes, a feature called superposition. When a measurement is made, we observe one result. This short introduction is a starting point; the full theory uses mathematics and careful experiments.",
        ],
        "resources": [
            {"label": "NIST: Five Concepts That Help Explain Quantum Mechanics", "url": "https://www.nist.gov/comment/158306"},
        ],
    },
]


RELATED = {
    "solar-system": ["gravity", "stars"],
    "stars": ["solar-system", "gravity", "black-holes", "light"],
    "gravity": ["solar-system", "stars", "black-holes"],
    "black-holes": ["gravity", "stars", "light"],
    "light": ["stars", "black-holes", "quantum-basics"],
    "quantum-basics": ["light"],
}


GLOSSARY = [
    ("Accretion disk", "A rotating disk of gas and dust that can form around a massive object.", "black-holes"),
    ("Electromagnetic spectrum", "The full range of electromagnetic radiation, including radio waves, visible light, and X-rays.", "light"),
    ("Event horizon", "The boundary around a black hole beyond which light cannot escape to a distant observer.", "black-holes"),
    ("Fusion", "A process in which atomic nuclei join together and release energy.", "stars"),
    ("Galaxy", "A large collection of stars, gas, dust, and other matter held together by gravity.", "stars"),
    ("Gravity", "An attraction between objects that have mass; it shapes motion from falling objects to planetary orbits.", "gravity"),
    ("Light-year", "The distance light travels in one year; it is a unit of distance, not time.", "light"),
    ("Mass", "A measure of how much matter an object contains.", "gravity"),
    ("Orbit", "The curved path one object follows around another under gravity.", "solar-system"),
    ("Photon", "A quantum, or smallest discrete packet, of electromagnetic radiation.", "light"),
    ("Spectrum", "A spread of light into its component wavelengths, which can carry clues about its source.", "light"),
    ("Superposition", "A quantum state that combines possible measurement outcomes before a measurement is made.", "quantum-basics"),
]


QUIZZES = {
    "solar-system": [
        ("What holds the planets in orbit around the Sun?", ["The Sun's gravity", "Earth's atmosphere", "Magnetism from the Moon"], 0, "The Sun's gravity helps keep the planets in their orbits."),
        ("Which statement about our solar system is correct?", ["The Sun is a planet", "The Sun is a star", "All planets are made of gas"], 1, "The Sun is the star at the center of our solar system."),
    ],
    "stars": [
        ("What process releases energy in the core of most stars?", ["Nuclear fusion", "Evaporation", "Reflection"], 0, "Fusion joins light nuclei and releases energy."),
        ("What is the Sun?", ["A planet", "A star", "A black hole"], 1, "The Sun is the star closest to Earth."),
    ],
    "gravity": [
        ("What does gravity do between objects that have mass?", ["Attracts them", "Stops time everywhere", "Makes them glow"], 0, "Gravity is an attraction between objects with mass."),
        ("What is an orbit?", ["A path around another object", "A type of star", "A measure of temperature"], 0, "An orbit is a curved path shaped by gravity and motion."),
    ],
    "black-holes": [
        ("What is the event horizon?", ["The boundary beyond which light cannot escape", "The bright center of every galaxy", "A ring of planets"], 0, "The event horizon marks the boundary around a black hole."),
        ("How can astronomers detect a black hole that emits no light from inside its event horizon?", ["By studying effects on nearby matter and light", "By listening for sound", "By watching it reflect sunlight"], 0, "Nearby stars, hot gas, and bent light can reveal a black hole's presence."),
    ],
    "light": [
        ("What can a spectrum help astronomers learn?", ["An object's ingredients and motion", "The object's name", "The exact age of every planet"], 0, "Patterns in a spectrum can reveal properties such as composition and motion."),
        ("Which kind of light can a telescope observe?", ["Only visible light", "Different parts of the electromagnetic spectrum", "Only sunlight"], 1, "Telescopes are designed to collect different wavelengths, including invisible ones."),
    ],
    "quantum-basics": [
        ("Quantum physics is mainly used to describe...", ["Very small scales such as atoms and photons", "Only the motion of galaxies", "Weather patterns"], 0, "Quantum physics describes matter and light at very small scales."),
        ("What does superposition describe in this introduction?", ["A quantum state combining possible outcomes", "A planet's orbit", "The color of a star"], 0, "Superposition is a combination of possible quantum measurement outcomes."),
    ],
}


@contextmanager
def database():
    """Open one SQLite connection and always close it after the operation."""
    path = Path(app.config["DATABASE_PATH"])
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3_connect(path)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def sqlite3_connect(path):
    # Kept in a tiny helper so all database access uses the same path.
    return sqlite3.connect(str(path))


def initialize_database():
    """Create tables and insert the starter library once."""
    with database() as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                level TEXT NOT NULL,
                read_time TEXT NOT NULL,
                summary TEXT NOT NULL,
                key_idea TEXT NOT NULL,
                paragraphs_json TEXT NOT NULL,
                resources_json TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS topic_links (
                topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
                related_topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
                PRIMARY KEY (topic_id, related_topic_id),
                CHECK (topic_id != related_topic_id)
            );
            CREATE TABLE IF NOT EXISTS glossary (
                term TEXT PRIMARY KEY COLLATE NOCASE,
                definition TEXT NOT NULL,
                topic_slug TEXT NOT NULL REFERENCES topics(slug)
            );
            CREATE TABLE IF NOT EXISTS quiz_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
                question TEXT NOT NULL,
                options_json TEXT NOT NULL,
                correct_index INTEGER NOT NULL,
                explanation TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS progress (
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                topic_id INTEGER NOT NULL REFERENCES topics(id) ON DELETE CASCADE,
                best_score INTEGER NOT NULL DEFAULT 0,
                attempts INTEGER NOT NULL DEFAULT 0,
                completed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user_id, topic_id)
            );
            """
        )

        for topic in TOPICS:
            db.execute(
                """INSERT OR IGNORE INTO topics
                   (slug, title, category, level, read_time, summary, key_idea,
                    paragraphs_json, resources_json)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    topic["slug"], topic["title"], topic["category"], topic["level"],
                    topic["read_time"], topic["summary"], topic["key_idea"],
                    json.dumps(topic["paragraphs"], ensure_ascii=False),
                    json.dumps(topic["resources"], ensure_ascii=False),
                ),
            )

        topic_ids = {
            row["slug"]: row["id"] for row in db.execute("SELECT id, slug FROM topics")
        }
        for slug, related_slugs in RELATED.items():
            for related_slug in related_slugs:
                db.execute(
                    "INSERT OR IGNORE INTO topic_links (topic_id, related_topic_id) VALUES (?, ?)",
                    (topic_ids[slug], topic_ids[related_slug]),
                )

        for term, definition, topic_slug in GLOSSARY:
            db.execute(
                "INSERT OR IGNORE INTO glossary (term, definition, topic_slug) VALUES (?, ?, ?)",
                (term, definition, topic_slug),
            )

        for slug, questions in QUIZZES.items():
            topic_id = topic_ids[slug]
            for question, options, correct_index, explanation in questions:
                db.execute(
                    """INSERT INTO quiz_questions
                       (topic_id, question, options_json, correct_index, explanation)
                       SELECT ?, ?, ?, ?, ?
                       WHERE NOT EXISTS (
                           SELECT 1 FROM quiz_questions WHERE topic_id = ? AND question = ?
                       )""",
                    (topic_id, question, json.dumps(options), correct_index,
                     explanation, topic_id, question),
                )


def csrf_token():
    token = session.get("csrf_token")
    if token is None:
        token = secrets.token_urlsafe(24)
        session["csrf_token"] = token
    return token


@app.before_request
def check_csrf_token():
    if request.method == "POST":
        expected = session.get("csrf_token", "")
        received = request.headers.get("X-CSRF-Token", "")
        if not expected or not received or not hmac.compare_digest(expected, received):
            return jsonify({"error": "Your session token is missing or expired. Refresh the page and try again."}), 400


@app.after_request
def add_security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
        "connect-src 'self'; base-uri 'self'; frame-ancestors 'none'"
    )
    return response


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"error": "Sign in to view your saved progress."}), 401
        return view(*args, **kwargs)

    return wrapped


def topic_summary(row):
    return {
        "slug": row["slug"],
        "title": row["title"],
        "category": row["category"],
        "level": row["level"],
        "read_time": row["read_time"],
        "summary": row["summary"],
    }


@app.get("/")
def home():
    return render_template("index.html", csrf_token=csrf_token())


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/api/topics")
def list_topics():
    with database() as db:
        rows = db.execute(
            "SELECT slug, title, category, level, read_time, summary FROM topics ORDER BY id"
        ).fetchall()
    return jsonify({"topics": [topic_summary(row) for row in rows]})


@app.get("/api/topics/<slug>")
def get_topic(slug):
    with database() as db:
        row = db.execute("SELECT * FROM topics WHERE slug = ?", (slug,)).fetchone()
        if row is None:
            return jsonify({"error": "Topic not found."}), 404
        questions = db.execute(
            "SELECT id, question, options_json FROM quiz_questions WHERE topic_id = ? ORDER BY id",
            (row["id"],),
        ).fetchall()
        related = db.execute(
            """SELECT t.slug, t.title, t.category, t.level, t.read_time, t.summary
               FROM topic_links l JOIN topics t ON t.id = l.related_topic_id
               WHERE l.topic_id = ? ORDER BY t.title""",
            (row["id"],),
        ).fetchall()

    topic = topic_summary(row)
    topic.update({
        "key_idea": row["key_idea"],
        "paragraphs": json.loads(row["paragraphs_json"]),
        "resources": json.loads(row["resources_json"]),
        "related": [topic_summary(item) for item in related],
        "quiz": [
            {"id": question["id"], "question": question["question"],
             "options": json.loads(question["options_json"])}
            for question in questions
        ],
    })
    return jsonify({"topic": topic})


@app.get("/api/glossary")
def list_glossary():
    query = request.args.get("q", "").strip()
    with database() as db:
        if query:
            search = f"%{query}%"
            rows = db.execute(
                """SELECT term, definition, topic_slug FROM glossary
                   WHERE term LIKE ? OR definition LIKE ? ORDER BY term LIMIT 100""",
                (search, search),
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT term, definition, topic_slug FROM glossary ORDER BY term LIMIT 100"
            ).fetchall()
    return jsonify({"terms": [dict(row) for row in rows]})


@app.get("/api/me")
def who_am_i():
    user_id = session.get("user_id")
    if user_id is None:
        return jsonify({"user": None})
    with database() as db:
        user = db.execute("SELECT id, username FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None:
        session.clear()
        return jsonify({"user": None})
    return jsonify({"user": {"id": user["id"], "username": user["username"]}})


@app.post("/api/auth/register")
def register():
    payload = request.get_json(silent=True) or {}
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", ""))
    if not re.fullmatch(r"[A-Za-z0-9_]{3,24}", username):
        return jsonify({"error": "Use a username with 3-24 letters, numbers, or underscores."}), 400
    if len(password) < 8 or len(password) > 128:
        return jsonify({"error": "Use a password between 8 and 128 characters."}), 400

    try:
        with database() as db:
            cursor = db.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, generate_password_hash(password)),
            )
            user_id = cursor.lastrowid
    except sqlite3.IntegrityError:
        # Do not reveal account details or database errors to the browser.
        return jsonify({"error": "That username is already in use."}), 409

    session["user_id"] = user_id
    return jsonify({"user": {"id": user_id, "username": username}}), 201


@app.post("/api/auth/login")
def login():
    payload = request.get_json(silent=True) or {}
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", ""))
    with database() as db:
        user = db.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ? COLLATE NOCASE",
            (username,),
        ).fetchone()
    if user is None or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Username or password is incorrect."}), 401
    session["user_id"] = user["id"]
    return jsonify({"user": {"id": user["id"], "username": user["username"]}})


@app.post("/api/auth/logout")
def logout():
    session.pop("user_id", None)
    return jsonify({"ok": True})


@app.get("/api/progress")
@login_required
def get_progress():
    user_id = session["user_id"]
    with database() as db:
        rows = db.execute(
            """SELECT t.slug, t.title, p.best_score, p.attempts, p.completed_at
               FROM progress p JOIN topics t ON t.id = p.topic_id
               WHERE p.user_id = ? ORDER BY t.title""",
            (user_id,),
        ).fetchall()
    return jsonify({"progress": [dict(row) for row in rows]})


@app.post("/api/topics/<slug>/quiz")
def submit_quiz(slug):
    payload = request.get_json(silent=True) or {}
    answers = payload.get("answers")
    if not isinstance(answers, list):
        return jsonify({"error": "Send one answer for each quiz question."}), 400

    with database() as db:
        topic = db.execute("SELECT id FROM topics WHERE slug = ?", (slug,)).fetchone()
        if topic is None:
            return jsonify({"error": "Topic not found."}), 404
        questions = db.execute(
            "SELECT id, question, options_json, correct_index, explanation "
            "FROM quiz_questions WHERE topic_id = ? ORDER BY id",
            (topic["id"],),
        ).fetchall()
        expected_ids = {question["id"] for question in questions}
        submitted = {}
        for answer in answers:
            if not isinstance(answer, dict):
                return jsonify({"error": "Quiz answers are not in the expected format."}), 400
            question_id = answer.get("question_id")
            choice = answer.get("choice")
            if isinstance(question_id, bool) or not isinstance(question_id, int):
                return jsonify({"error": "Quiz answers are not in the expected format."}), 400
            if isinstance(choice, bool) or not isinstance(choice, int):
                return jsonify({"error": "Choose an answer for each question."}), 400
            if question_id in submitted:
                return jsonify({"error": "A question was answered more than once."}), 400
            submitted[question_id] = choice

        if set(submitted) != expected_ids:
            return jsonify({"error": "Answer every question in this quiz."}), 400

        feedback = []
        correct_count = 0
        for question in questions:
            options = json.loads(question["options_json"])
            choice = submitted[question["id"]]
            if choice < 0 or choice >= len(options):
                return jsonify({"error": "One of your answers is not valid."}), 400
            is_correct = choice == question["correct_index"]
            correct_count += int(is_correct)
            feedback.append({
                "question": question["question"],
                "selected": options[choice],
                "correct_answer": options[question["correct_index"]],
                "correct": is_correct,
                "explanation": question["explanation"],
            })

        score = round((correct_count / len(questions)) * 100) if questions else 0
        user_id = session.get("user_id")
        if user_id is not None:
            db.execute(
                """INSERT INTO progress (user_id, topic_id, best_score, attempts)
                   VALUES (?, ?, ?, 1)
                   ON CONFLICT(user_id, topic_id) DO UPDATE SET
                     best_score = MAX(progress.best_score, excluded.best_score),
                     attempts = progress.attempts + 1,
                     completed_at = CURRENT_TIMESTAMP""",
                (user_id, topic["id"], score),
            )

    return jsonify({
        "score": score,
        "correct_count": correct_count,
        "total": len(questions),
        "saved": user_id is not None,
        "feedback": feedback,
    })


initialize_database()


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true")
