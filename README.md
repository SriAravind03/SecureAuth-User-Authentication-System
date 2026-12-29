# SecureAuth

Local Flask demo with email registration, sign-in, a private account dashboard and POST sign-out. All assets are local. Werkzeug hashes new passwords before storage. Forms carry a session-specific token, and sessions expire after 30 minutes of inactivity.

## Run

Use Python 3.11 or later in a virtual environment.

```sh
python -m pip install -r requirements.txt
python app.py
```

Open [the demo](http://127.0.0.1:5003) and use fictional details with a unique practice password. A random session key is generated at startup unless you provide `SECRET_KEY` through the environment.

## Previous versions

The old demo used plaintext passwords in a published `users.db`. This version starts with a separate private `instance/accounts.sqlite3` and does not read or migrate that file. Create fresh demo accounts. Untracking a database leaves older commits intact. If you reused a real password in the old demo, change it anywhere you used it.

## Tests

Run `python -m unittest -v` to exercise account creation, input validation, login, dashboard access and logout with temporary data. Keep the demo on a local machine. It does not provide email verification, recovery or production login throttling.
