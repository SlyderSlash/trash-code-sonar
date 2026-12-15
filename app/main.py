"""
TRASHCODE - application Flask VOLONTAIREMENT VULNERABLE.

!! A des fins pedagogiques uniquement (demo SonarCloud / OWASP ZAP).
!! Ne JAMAIS deployer sur un serveur public ni avec des donnees reelles.
"""
import os
import pickle
import random
import subprocess
import hashlib
import sqlite3
import xml.etree.ElementTree as ET

import requests
import yaml
from flask import Flask, request, redirect, make_response, render_template_string, session

from app.helpers import compute_discount, compute_discount_vip, format_user, legacy_report

app = Flask(__name__)

# VULN: secrets codes en dur (Sonar: S6418 / S2068)
app.secret_key = "super-secret-key-123"
DB_PASSWORD = "admin123"
AWS_ACCESS_KEY_ID = "AKIAIOSFODNN7EXAMPLE"
AWS_SECRET_ACCESS_KEY = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
API_TOKEN = "ghp_1234567890abcdefghijklmnopqrstuvwxyz"

DB_PATH = "trash.db"
UPLOAD_DIR = "uploads"


def get_db():
    return sqlite3.connect(DB_PATH)


def init_db():
    db = get_db()
    cur = db.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, username TEXT, password TEXT, role TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY, author TEXT, content TEXT)")
    cur.execute("DELETE FROM users")
    # VULN: mots de passe hashes en MD5 sans sel (Sonar: S4790)
    for name, pwd, role in [("admin", "admin", "admin"), ("alice", "password", "user"), ("bob", "123456", "user")]:
        cur.execute(
            "INSERT INTO users (username, password, role) VALUES ('%s', '%s', '%s')"
            % (name, hashlib.md5(pwd.encode()).hexdigest(), role)
        )
    db.commit()
    db.close()


@app.route("/")
def index():
    return render_template_string(
        """
        <h1>TrashCode - appli volontairement vulnerable</h1>
        <ul>
          <li><a href="/hello?name=World">Hello (XSS reflechi)</a></li>
          <li><a href="/search?q=alice">Recherche (SQLi)</a></li>
          <li><a href="/guestbook">Livre d'or (XSS stocke)</a></li>
          <li><a href="/ping?host=127.0.0.1">Ping (injection de commande)</a></li>
          <li><a href="/download?file=README.md">Download (path traversal)</a></li>
          <li><a href="/fetch?url=http://example.com">Fetch (SSRF)</a></li>
          <li><a href="/calc?expr=1%2B1">Calc (eval)</a></li>
          <li><a href="/redirect?url=/">Redirect (open redirect)</a></li>
          <li><a href="/upload">Upload (fichier non controle)</a></li>
          <li><a href="/login">Login (SQLi + brute force)</a></li>
        </ul>
        """
    )


# VULN: XSS reflechi (Sonar: S5131)
@app.route("/hello")
def hello():
    name = request.args.get("name", "")
    return "<h1>Hello " + name + "</h1>"


# VULN: injection SQL (Sonar: S3649)
@app.route("/search")
def search():
    q = request.args.get("q", "")
    db = get_db()
    rows = db.execute("SELECT id, username, role FROM users WHERE username LIKE '%" + q + "%'").fetchall()
    return {"results": rows}


# VULN: injection SQL + MD5 + pas de rate limit + cookie non securise
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return """<form method="post">
            <input name="username"><input name="password" type="password">
            <button>Login</button></form>"""
    username = request.form["username"]
    password = hashlib.md5(request.form["password"].encode()).hexdigest()
    db = get_db()
    query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"
    user = db.execute(query).fetchone()
    if user:
        session["user"] = user[1]
        resp = make_response("Bienvenue " + user[1])
        # VULN: cookie sans HttpOnly / Secure / SameSite
        resp.set_cookie("role", user[3], httponly=False, secure=False)
        return resp
    # VULN: message different selon l'erreur = enumeration d'utilisateurs
    return "Mot de passe incorrect pour " + username, 401


# VULN: XSS stocke + pas de CSRF
@app.route("/guestbook", methods=["GET", "POST"])
def guestbook():
    db = get_db()
    if request.method == "POST":
        db.execute(
            "INSERT INTO messages (author, content) VALUES ('%s', '%s')"
            % (request.form["author"], request.form["content"])
        )
        db.commit()
    rows = db.execute("SELECT author, content FROM messages").fetchall()
    html = "<h1>Livre d'or</h1>"
    for author, content in rows:
        html += "<p><b>" + author + "</b>: " + content + "</p>"
    html += '<form method="post"><input name="author"><input name="content"><button>Envoyer</button></form>'
    return html


# VULN: injection de commande (Sonar: S4721)
@app.route("/ping")
def ping():
    host = request.args.get("host", "127.0.0.1")
    output = subprocess.check_output("ping -c 1 " + host, shell=True)
    return "<pre>" + output.decode() + "</pre>"


# VULN: path traversal (Sonar: S2083)
@app.route("/download")
def download():
    filename = request.args.get("file", "")
    with open(filename, "r") as f:
        return f.read()


# VULN: SSRF + verification TLS desactivee (Sonar: S5144, S4830)
@app.route("/fetch")
def fetch():
    url = request.args.get("url", "")
    r = requests.get(url, verify=False)
    return r.text


# VULN: eval sur entree utilisateur (Sonar: S5334)
@app.route("/calc")
def calc():
    expr = request.args.get("expr", "0")
    return str(eval(expr))


# VULN: deserialisation non sure pickle / yaml (Sonar: S5135)
@app.route("/load", methods=["POST"])
def load():
    kind = request.args.get("kind", "yaml")
    data = request.get_data()
    if kind == "pickle":
        return str(pickle.loads(data))
    return str(yaml.load(data, Loader=yaml.Loader))


# VULN: XXE-like / parsing XML non fiable
@app.route("/xml", methods=["POST"])
def parse_xml():
    root = ET.fromstring(request.data)
    return root.tag


# VULN: open redirect (Sonar: S5146)
@app.route("/redirect")
def open_redirect():
    return redirect(request.args.get("url", "/"))


# VULN: upload sans controle d'extension, de taille, ni de nom
@app.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "POST":
        f = request.files["file"]
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        f.save(os.path.join(UPLOAD_DIR, f.filename))
        return "Fichier enregistre : " + f.filename
    return '<form method="post" enctype="multipart/form-data"><input type="file" name="file"><button>Envoyer</button></form>'


# VULN: PRNG non cryptographique pour un token (Sonar: S2245)
@app.route("/reset-token")
def reset_token():
    return str(random.randint(100000, 999999))


# VULN: controle d'acces absent (IDOR + pas d'auth)
@app.route("/admin/users")
def admin_users():
    db = get_db()
    return {"users": db.execute("SELECT * FROM users").fetchall()}


# VULN: fuite d'information via les erreurs
@app.errorhandler(Exception)
def handle_error(e):
    import traceback
    return "<pre>" + traceback.format_exc() + "\nDB_PASSWORD=" + DB_PASSWORD + "</pre>", 500


# --- Mauvaise qualite de code (code smells) ---

@app.route("/price")
def price():
    try:
        amount = float(request.args.get("amount", 0))
        kind = request.args.get("kind", "normal")
        return str(compute_discount(amount, kind))
    except:  # noqa  Sonar: S5754 bare except
        pass


@app.route("/price-vip")
def price_vip():
    amount = float(request.args.get("amount", 0))
    return str(compute_discount_vip(amount, request.args.get("kind", "normal")))


@app.route("/user")
def user():
    return format_user(request.args.get("name"), request.args.get("age"), request.args.get("role"))


@app.route("/report")
def report():
    return legacy_report(request.args.get("a"), request.args.get("b"), request.args.get("c"))


if __name__ == "__main__":
    init_db()
    # VULN: debug=True expose la console Werkzeug (RCE) + ecoute sur toutes les interfaces
    app.run(host="0.0.0.0", port=5000, debug=True)
