import tempfile
import unittest
from pathlib import Path

from app import create_app
from database import get_db_connection


class Accounts(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.app = create_app({"TESTING": True, "DATABASE": str(Path(temp.name)/"accounts.sqlite3")})
        self.client = self.app.test_client()
        self.client.get("/register")
        self.form = {"email":"Test@Example.org", "password":"unique sample pass"}

    def post(self, path):
        with self.client.session_transaction() as session:
            token = session["csrf"]
        return self.client.post(path, data={**self.form,"csrf":token}, follow_redirects=True)

    def test_roundtrip(self):
        self.assertIn(b"Account created", self.post("/register").data)
        with self.app.app_context():
            row = get_db_connection().execute("SELECT * FROM accounts").fetchone()
            self.assertNotEqual(row["password_hash"],self.form["password"])
        self.form["email"]="test@example.org"
        self.assertEqual(self.post("/register").status_code,400)
        self.assertIn(b"test@example.org",self.post("/login").data)
        self.assertEqual(self.client.get("/logout").status_code,405)
        self.post("/logout")
        self.assertEqual(self.client.get("/dashboard").status_code,302)

    def test_validation(self):
        self.assertEqual(self.client.post("/register",data=self.form).status_code,400)
        self.form["password"]="short"
        self.assertEqual(self.post("/register").status_code,400)
        self.form.update(email="invalid",password="unique sample pass")
        self.assertEqual(self.post("/register").status_code,400)
