#!/usr/bin/env python3
"""FuraxOS API — backend comptes / clés Pro (stdlib uniquement).

Routes :
  GET  /                 → état du service
  POST /api/signup       {name,email,password}
  POST /api/login        {email,password}      → {token, user}
  POST /api/logout       (Bearer)
  GET  /api/me           (Bearer)              → {user}
  POST /api/pro          {key}  (Bearer)       → attache une clé Pro (checksum vérifié)
  GET  /api/machines     (Bearer)
"""
import hashlib
import json
import os
import re
import secrets
import sqlite3
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

DB = os.environ.get("FURAX_DB", "/tmp/furaxos.db")
PORT = int(os.environ.get("PORT", "8080"))
CORS = os.environ.get("CORS_ORIGIN", "*")
KEY_RE = re.compile(r"^FX1-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$")


def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
        salt TEXT NOT NULL, hash TEXT NOT NULL, token TEXT, plan TEXT DEFAULT 'free',
        pro_key TEXT, created TEXT NOT NULL)""")
    c.execute("""CREATE TABLE IF NOT EXISTS machines(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, name TEXT,
        os TEXT, slot TEXT, last TEXT)""")
    return c


def pw_hash(password: str, salt: bytes) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 150_000).hex()


def pro_key_valid(key: str) -> bool:
    k = (key or "").strip().upper()
    if not KEY_RE.match(k):
        return False
    body, chk = "-".join(k.split("-")[:3]), k.split("-")[3]
    return hashlib.sha256(body.encode()).hexdigest()[:4].upper() == chk


def user_json(c, u):
    machines = [dict(m) for m in c.execute(
        "SELECT name, os, slot, last FROM machines WHERE user_id=? ORDER BY id", (u["id"],))]
    return {"name": u["name"], "email": u["email"], "createdAt": u["created"],
            "plan": u["plan"] or "free", "proKey": u["pro_key"], "machines": machines}


class Handler(BaseHTTPRequestHandler):
    server_version = "furaxos-api/1.0"

    def log_message(self, fmt, *args):  # logs courts
        print("%s %s" % (time.strftime("%H:%M:%S"), fmt % args), flush=True)

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", CORS)
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Vary", "Origin")

    def _json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return {}

    def _user(self, c):
        h = self.headers.get("Authorization", "")
        if not h.startswith("Bearer "):
            return None
        t = h[7:].strip()
        if not t:
            return None
        return c.execute("SELECT * FROM users WHERE token=?", (t,)).fetchone()

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path.rstrip("/") or "/"
        c = conn()
        if path == "/":
            return self._json(200, {"service": "furaxos-api", "ok": True, "time": int(time.time())})
        if path == "/api/me":
            u = self._user(c)
            if not u:
                return self._json(401, {"error": "non authentifié"})
            return self._json(200, {"user": user_json(c, u)})
        if path == "/api/machines":
            u = self._user(c)
            if not u:
                return self._json(401, {"error": "non authentifié"})
            return self._json(200, {"machines": user_json(c, u)["machines"]})
        return self._json(404, {"error": "not found"})

    def do_POST(self):
        path = urlparse(self.path).path.rstrip("/")
        c = conn()
        b = self._body()

        if path == "/api/signup":
            name = (b.get("name") or "").strip()
            email = (b.get("email") or "").strip().lower()
            pw = b.get("password") or ""
            if len(name) < 2:
                return self._json(400, {"error": "Nom trop court (2 caractères minimum)."})
            if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
                return self._json(400, {"error": "Adresse e-mail invalide."})
            if len(pw) < 8:
                return self._json(400, {"error": "Mot de passe : 8 caractères minimum."})
            if c.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
                return self._json(409, {"error": "Un compte existe déjà avec cet e-mail."})
            salt = secrets.token_bytes(16)
            tok = secrets.token_urlsafe(32)
            now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
            cur = c.execute(
                "INSERT INTO users(name,email,salt,hash,token,plan,created) VALUES(?,?,?,?,?,'free',?)",
                (name, email, salt.hex(), pw_hash(pw, salt), tok, now))
            uid = cur.lastrowid
            c.execute("INSERT INTO machines(user_id,name,os,slot,last) VALUES(?,?,?,?,?)",
                      (uid, "vps-1", "FuraxOS 0.7", "A", now))
            c.commit()
            u = c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
            return self._json(201, {"token": tok, "user": user_json(c, u)})

        if path == "/api/login":
            email = (b.get("email") or "").strip().lower()
            pw = b.get("password") or ""
            u = c.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
            if not u or pw_hash(pw, bytes.fromhex(u["salt"])) != u["hash"]:
                return self._json(401, {"error": "E-mail ou mot de passe incorrect."})
            tok = secrets.token_urlsafe(32)
            c.execute("UPDATE users SET token=? WHERE id=?", (tok, u["id"]))
            c.commit()
            u = c.execute("SELECT * FROM users WHERE id=?", (u["id"],)).fetchone()
            return self._json(200, {"token": tok, "user": user_json(c, u)})

        if path == "/api/logout":
            u = self._user(c)
            if u:
                c.execute("UPDATE users SET token=NULL WHERE id=?", (u["id"],))
                c.commit()
            return self._json(200, {"ok": True})

        if path == "/api/pro":
            u = self._user(c)
            if not u:
                return self._json(401, {"error": "non authentifié"})
            key = (b.get("key") or "").strip().upper()
            if not pro_key_valid(key):
                return self._json(400, {"error": "Clé refusée : format FX1-XXXX-XXXX-XXXX ou checksum invalide."})
            c.execute("UPDATE users SET pro_key=?, plan='pro' WHERE id=?", (key, u["id"]))
            c.commit()
            u = c.execute("SELECT * FROM users WHERE id=?", (u["id"],)).fetchone()
            return self._json(200, {"user": user_json(c, u)})

        return self._json(404, {"error": "not found"})


if __name__ == "__main__":
    conn().close()
    print("furaxos-api écoute sur 0.0.0.0:%d" % PORT, flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
