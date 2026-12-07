"""Small end-to-end checks using Flask's built-in test client."""

import unittest
from pathlib import Path

from app import app, initialize_database


class AstroArchiveTests(unittest.TestCase):
    def setUp(self):
        self.original_database_path = app.config["DATABASE_PATH"]
        self.test_database_path = Path(__file__).resolve().parents[1] / "instance" / "test.db"
        self.test_database_path.parent.mkdir(parents=True, exist_ok=True)
        for suffix in ("", "-shm", "-wal"):
            candidate = Path(str(self.test_database_path) + suffix)
            if candidate.exists():
                candidate.unlink()
        app.config["TESTING"] = True
        app.config["DATABASE_PATH"] = str(self.test_database_path)
        initialize_database()
        self.client = app.test_client()
        self.client.get("/")  # Creates the session token used by POST requests.
        with self.client.session_transaction() as browser_session:
            self.csrf_token = browser_session["csrf_token"]

    def tearDown(self):
        app.config["DATABASE_PATH"] = self.original_database_path
        app.config["TESTING"] = False
        for suffix in ("", "-shm", "-wal"):
            candidate = Path(str(self.test_database_path) + suffix)
            if candidate.exists():
                candidate.unlink()

    def post(self, path, payload):
        return self.client.post(
            path,
            json=payload,
            headers={"X-CSRF-Token": self.csrf_token},
        )

    def register(self, username="star_reader", password="curious123"):
        return self.post(
            "/api/auth/register",
            {"username": username, "password": password},
        )

    def test_library_and_glossary_are_public(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/health").get_json()["status"], "ok")
        topics = self.client.get("/api/topics").get_json()["topics"]
        glossary = self.client.get("/api/glossary?q=gravity").get_json()["terms"]

        self.assertEqual(len(topics), 6)
        self.assertTrue(any(term["term"] == "Gravity" for term in glossary))

    def test_quiz_hides_answer_key_and_saves_best_score_for_signed_in_user(self):
        topic = self.client.get("/api/topics/solar-system").get_json()["topic"]
        self.assertNotIn("correct_index", str(topic))
        self.assertEqual(len(topic["quiz"]), 2)

        created = self.register()
        self.assertEqual(created.status_code, 201)

        question_ids = [question["id"] for question in topic["quiz"]]
        first_attempt = self.post(
            "/api/topics/solar-system/quiz",
            {"answers": [
                {"question_id": question_ids[0], "choice": 0},
                {"question_id": question_ids[1], "choice": 0},
            ]},
        )
        self.assertEqual(first_attempt.status_code, 200)
        self.assertTrue(first_attempt.get_json()["saved"])

        best_attempt = self.post(
            "/api/topics/solar-system/quiz",
            {"answers": [
                {"question_id": question_ids[0], "choice": 0},
                {"question_id": question_ids[1], "choice": 1},
            ]},
        )
        self.assertEqual(best_attempt.get_json()["score"], 100)

        progress = self.client.get("/api/progress").get_json()["progress"]
        self.assertEqual(len(progress), 1)
        self.assertEqual(progress[0]["best_score"], 100)
        self.assertEqual(progress[0]["attempts"], 2)

        self.post("/api/auth/logout", {})
        self.register(username="second_reader")
        second_user_progress = self.client.get("/api/progress").get_json()["progress"]
        self.assertEqual(second_user_progress, [])

    def test_progress_requires_sign_in_and_csrf_protects_writes(self):
        self.assertEqual(self.client.get("/api/progress").status_code, 401)
        response = self.client.post(
            "/api/auth/register",
            json={"username": "star_reader", "password": "curious123"},
        )
        self.assertEqual(response.status_code, 400)

    def test_login_logout_and_username_conflict(self):
        self.assertEqual(self.register().status_code, 201)
        self.assertEqual(self.register(username="STAR_READER").status_code, 409)
        self.assertEqual(self.post("/api/auth/logout", {}).status_code, 200)
        self.assertIsNone(self.client.get("/api/me").get_json()["user"])

        signed_in = self.post(
            "/api/auth/login",
            {"username": "STAR_READER", "password": "curious123"},
        )
        self.assertEqual(signed_in.status_code, 200)
        self.assertEqual(signed_in.get_json()["user"]["username"], "star_reader")

    def test_bad_input_is_rejected(self):
        # A wrong password, a too-short password, an unknown topic, and incomplete
        # quiz answers should all be refused with a clear error code.
        self.register()
        self.post("/api/auth/logout", {})
        wrong = self.post("/api/auth/login", {"username": "star_reader", "password": "not-right"})
        self.assertEqual(wrong.status_code, 401)
        short = self.post("/api/auth/register", {"username": "new_reader", "password": "short"})
        self.assertEqual(short.status_code, 400)
        self.assertEqual(self.client.get("/api/topics/not-a-topic").status_code, 404)
        incomplete = self.post("/api/topics/solar-system/quiz", {"answers": []})
        self.assertEqual(incomplete.status_code, 400)


if __name__ == "__main__":
    unittest.main()
