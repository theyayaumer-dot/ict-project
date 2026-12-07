# AstroArchive

AstroArchive is a small, beginner-friendly learning site for astronomy and fundamental physics. It turns the proposal into a working full-stack project with a searchable topic library, connected concepts, a glossary, short quizzes, accounts, and saved quiz progress.

The project intentionally uses **HTML, CSS, plain JavaScript, Python Flask, and SQLite**. It has no JavaScript framework, paid API, image assets, AI model, vector database, or build step. The planet illustration is CSS, and the learning content is seeded into the database by `app.py` the first time it runs.

## What a student can demonstrate

- Browse and search six short learning topics.
- Open a topic, follow related concepts, and visit its NASA or NIST references.
- Search a glossary of science terms.
- Take a two-question quiz. The server checks the answers and returns explanations.
- Create an account, sign in, and save the best score and attempt count for each topic.
- Sign out and see that saved progress requires authentication.

The topic list and quiz are available without an account. An account is only needed to save and view progress.

## Run locally

You need Python 3.10 or newer. In PowerShell, from this folder:

```powershell
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python app.py
```

Open <http://127.0.0.1:5000>. The SQLite database is created automatically at `instance/astroarchive.db`. Create an account from the site; there is no shared demo password.

Set a stable secret before running if you want sessions to survive app restarts:

```powershell
$env:APP_SECRET = "paste-a-long-random-secret-here"
py app.py
```

If you do not set `APP_SECRET`, the app creates a temporary random secret at startup. That is convenient for local experiments, but signing in again after a restart will be necessary.

## Test the implementation

The tests use Python's built-in `unittest` and Flask's test client. They use a temporary SQLite database and do not alter the local learning data.

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
```

The five checks cover public topic and glossary APIs, account creation, login and logout, username uniqueness, CSRF protection, quiz answer handling, private saved progress, and rejection of bad input (wrong password, short password, unknown topic, incomplete quiz).

The browser journeys were also checked by hand: search topics, open a topic, search the glossary, take a quiz as a guest, register, save a score, view progress, sign out, and confirm a second account sees no progress from the first.

## How the pieces fit together

```text
Browser: index.html + style.css + app.js
                    | JSON requests
                    v
Flask: page routes + API routes + quiz scoring + access checks
                    | SQL queries
                    v
SQLite: accounts + topics + glossary + quiz questions + progress
```

`app.py` creates the database tables and inserts the starter topics, glossary terms, concept links, and quiz questions. The browser asks Flask for JSON. Flask reads and writes SQLite, then returns JSON for the page to display.

### Database tables

| Table | Purpose |
| --- | --- |
| `users` | Username and one-way password hash |
| `topics` | Topic text, short summary, and reference links |
| `topic_links` | Connections between related topics |
| `glossary` | Science terms and their definitions |
| `quiz_questions` | Questions, answer choices, private correct answer, and explanation |
| `progress` | Each user's best score and number of attempts for a topic |

The main relationships are: one user can have progress rows for many topics; one topic has many quiz questions; and `topic_links` connects one topic to another.

```mermaid
erDiagram
  USERS ||--o{ PROGRESS : saves
  TOPICS ||--o{ PROGRESS : tracks
  TOPICS ||--o{ QUIZ_QUESTIONS : contains
  TOPICS ||--o{ GLOSSARY : explains
  TOPICS ||--o{ TOPIC_LINKS : source
  TOPICS ||--o{ TOPIC_LINKS : related
```

### Authentication and authorization

**Authentication** checks who signed in. Passwords are saved as hashes with Werkzeug; the original password is not stored. Flask keeps the signed-in user's ID in a signed session cookie.

**Authorization** checks what that signed-in user may access. The saved-progress API requires a user ID in the session, and each database query filters progress by that ID. One account cannot request another account's scores through these routes.

POST requests also need a session CSRF token. SQL statements use placeholders for user-provided values. The quiz answer key stays in SQLite; the topic API sends the browser only the question and choices, then Flask checks the submitted answers.

### Example: follow one quiz submission

1. `app.js` reads the selected radio buttons and sends the question IDs and choices to `POST /api/topics/<slug>/quiz`.
2. `app.py` loads the correct answers from SQLite and calculates the score on the server.
3. Flask returns the score and short explanations. If the browser session has a signed-in user ID, Flask also updates that user's best score and attempt count in `progress`.
4. `app.js` displays the result and refreshes the progress section. A guest can take the quiz, but needs to sign in and take it again to save a score.

## API map

| Method and path | Purpose | Sign-in |
| --- | --- | --- |
| `GET /api/topics` | List topics for search and cards | No |
| `GET /api/topics/<slug>` | Read a topic, links, resources, and quiz choices | No |
| `GET /api/glossary?q=gravity` | Search glossary definitions | No |
| `GET /api/me` | Check the current session | No |
| `POST /api/auth/register` | Create an account | No |
| `POST /api/auth/login` | Start a session | No |
| `POST /api/auth/logout` | End the current session (safe to call when signed out) | No |
| `POST /api/topics/<slug>/quiz` | Score a quiz; save it when signed in | No |
| `GET /api/progress` | Read the current user's saved scores | Yes |
| `GET /health` | Simple deployment health check | No |

All POST API calls require the `X-CSRF-Token` header shown in the page's `csrf-token` meta tag.

## Files to explain

| File | What it does |
| --- | --- |
| `app.py` | Flask routes, API, SQLite setup, seed content, account checks, and quiz scoring |
| `templates/index.html` | Page structure and accessible form labels |
| `static/style.css` | Responsive layout, colors, typography, and the CSS planet illustration |
| `static/app.js` | Calls the API and updates topic cards, glossary, account, quizzes, and progress |
| `tests/test_app.py` | End-to-end checks using temporary data |
| `requirements.txt` | The one external Python package: Flask |
| `.gitignore` | Keeps the local database, secrets, and Python cache out of GitHub |

## Project plan

**Problem.** Astronomy and physics material online is often either too technical for beginners or scattered across many sites. A newcomer does not know where to start or how ideas connect.

**Audience.** Students and curious adults with no science background.

**Objectives.**

1. Offer short, accurate introductions to core topics, written in plain language.
2. Show how topics connect (for example, gravity → orbits → black holes).
3. Point readers to trusted sources (NASA, NIST) to go further.
4. Let learners check their understanding with quizzes and, if they choose, save their progress.

**User stories.**

| As a... | I want to... | So that... |
| --- | --- | --- |
| Visitor | search and open topics without an account | I can start learning immediately |
| Visitor | look up a science word | I understand the lesson |
| Visitor | follow a related-topic link | I see how ideas connect |
| Learner | take a short quiz and see explanations | I know what I understood |
| Learner | create an account and save my best score | I can track my progress |
| Learner | trust that others cannot see my scores | my progress stays private |

**In scope:** six topics, glossary, related links, quizzes, accounts, saved progress, tests, deployment.
**Out of scope for this semester:** an admin content editor, more topics, social features, AI features.

**Risks and how they were handled.**

| Risk | Response |
| --- | --- |
| Too much content to check for accuracy | Kept to six short topics, each linked to NASA or NIST |
| Security mistakes with accounts | Used Werkzeug password hashing, signed sessions, CSRF tokens, and per-user SQL filters; covered by tests |
| Hard to explain a large codebase | One Python file, one JavaScript file, no framework or build step |
| Hosting cost | PythonAnywhere free tier supports Flask with SQLite |

The first version has six topics and a small glossary so the content can be explained and checked within a semester.

| Marking area | What AstroArchive provides |
| --- | --- |
| Project planning — 20% | Audience, scope, objectives, demo journey, and staged semester plan in this README |
| System design — 10% | Browser/API/database architecture, table map, relationships, and API list |
| Development and implementation — 50% | Working UI, Flask API, SQLite data, account flow, quizzes, progress, and automated tests |
| Deployment — 20% | GitHub push instructions and a PythonAnywhere deployment walkthrough; live hosting still needs an account and deployment |

Suggested stages: (1) define audience, topic boundary, and user journeys; (2) agree the database and API design; (3) implement topics, glossary, accounts, and quizzes; (4) test and rehearse the demo; (5) publish to GitHub and deploy.

Suggested demo order: open a topic as a guest, follow a connected concept, search “gravity” in the glossary, take a quiz, create an account, repeat the quiz, open “My progress,” then sign out and show that progress is private.

## GitHub and live deployment

With GitHub Desktop, open this folder as a repository, commit, and click **Publish repository**. With command-line Git instead, create an empty repository on GitHub, then run these commands from this folder and replace the URL with that repository's URL:

```powershell
git init
git add .
git commit -m "Build AstroArchive learning platform"
git branch -M main
git remote add origin https://github.com/YOUR-NAME/astroarchive.git
git push -u origin main
```

For a simple student deployment, PythonAnywhere can host a Flask app and provides SQLite to its accounts. See the [official Flask setup guide](https://help.pythonanywhere.com/pages/Flask/) and [database guide](https://help.pythonanywhere.com/pages/KindsOfDatabases/).

1. Create a PythonAnywhere account. On the **Web** tab, click **Add a new web app**, choose **Manual configuration**, and pick **Python 3.13**.
2. In a Bash console, clone your GitHub repository and install the package:

   ```bash
   git clone https://github.com/YOUR-NAME/astroarchive.git
   cd astroarchive
   python3.13 -m venv .venv   # must match the web app's Python version
   . .venv/bin/activate
   pip install -r requirements.txt
   ```

3. In the web app's WSGI configuration file, add the project directory to Python's path, set the secret and database location, and import the Flask app. Replace both example values:

   ```python
   import os
   import sys

   project_path = "/home/YOUR-USERNAME/astroarchive"
   if project_path not in sys.path:
       sys.path.insert(0, project_path)

   os.environ["APP_SECRET"] = "PASTE-A-LONG-RANDOM-SECRET-HERE"
   os.environ["DATABASE_PATH"] = project_path + "/instance/astroarchive.db"
   os.environ["COOKIE_SECURE"] = "true"

   from app import app as application
   ```

   Generate a secret in the Bash console with `python3 -c 'import secrets; print(secrets.token_hex(32))'`. Keep it private and do not commit it to GitHub.

4. Set the web app's virtualenv to `/home/YOUR-USERNAME/astroarchive/.venv`, click **Reload**, then open the public site. Check `/health`, create an account, complete a quiz, and confirm the saved score appears.
5. To update the site after a code change, run `git pull` in the project directory and click **Reload** in the web app.

This SQLite setup is suitable for a small class demo with low traffic. PythonAnywhere notes that SQLite can be slower on its filesystem and is not its recommended production database. A larger public service should move to a managed database and add deployment-specific monitoring and backups.

## Scope choices

- No AI, RAG, embeddings, vector database, or agent workflow is included because the proposal is a curated learning library, not an AI product.
- No image files are needed; the main planet artwork is drawn in CSS.
- There is no administrator dashboard or content editor. Topic content is intentionally kept in one understandable Python file for this first project.
- This is a semester demonstration app, not a large-scale production service. A public deployment should use a unique secret, HTTPS, and a persistent database.
