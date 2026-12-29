import os
import re
import secrets
import sqlite3
from datetime import timedelta
from pathlib import Path

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from database import close_db, get_db_connection, init_db


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        DATABASE=str(Path(app.instance_path) / "accounts.sqlite3"),
        SESSION_COOKIE_NAME="secureauth",
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_HTTPONLY=True,
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
        MAX_CONTENT_LENGTH=16384,
    )
    app.config.update(config or {})
    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()
    placeholder_hash = generate_password_hash(secrets.token_hex(24))

    @app.before_request
    def validate_form():
        if request.method == "POST":
            token = session.get("csrf")
            if not token or not secrets.compare_digest(token.encode(), request.form.get("csrf", "").encode()):
                abort(400, "Form expired. Reload the page and try again.")
        session.setdefault("csrf", secrets.token_urlsafe(32))

    @app.after_request
    def private_pages(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
        return response

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.route("/register", methods=["GET", "POST"])
    @app.route("/login", methods=["GET", "POST"])
    def account():
        signup = request.path == "/register"
        if request.method == "GET":
            return render_template("account.html", signup=signup)
        email = request.form.get("email", "").strip().casefold()
        password = request.form.get("password", "")
        if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            flash("Enter a valid email address.")
        elif not 12 <= len(password) <= 128:
            flash("Use a password with 12 to 128 characters.")
        else:
            db = get_db_connection()
            if signup:
                try:
                    with db:
                        db.execute("INSERT INTO accounts(email, password_hash) VALUES (?, ?)",
                                   (email, generate_password_hash(password)))
                except sqlite3.IntegrityError:
                    flash("Unable to create this account. Try signing in.")
                else:
                    flash("Account created. Sign in to continue.")
                    return redirect("/login", code=303)
            else:
                record = db.execute("SELECT id, password_hash FROM accounts WHERE email=?", (email,)).fetchone()
                matches = check_password_hash(record["password_hash"] if record else placeholder_hash, password)
                if record and matches:
                    session.clear()
                    session.permanent = True
                    session["user_id"] = record["id"]
                    return redirect(url_for("dashboard"), code=303)
                flash("Email or password incorrect.")
        return render_template("account.html", signup=signup, email=email), 400

    @app.get("/dashboard")
    def dashboard():
        user = get_db_connection().execute(
            "SELECT email, created_at FROM accounts WHERE id=?", (session.get("user_id"),)
        ).fetchone()
        if user is None:
            return redirect("/login")
        return render_template("dashboard.html", user=user)

    @app.post("/logout")
    def logout():
        session.clear()
        return redirect("/", code=303)

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5003)
