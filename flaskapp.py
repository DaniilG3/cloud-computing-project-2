from flask import Flask, render_template, request, redirect, url_for, send_file, flash
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "dg_cloud_project2_key" 

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "users.db")
UPLOAD_BOX = os.path.join(BASE_DIR, "upload_box") 
os.makedirs(UPLOAD_BOX, exist_ok=True)

def db_one(sql, params=()):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return row

def db_run(sql, params=()):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute(sql, params)
    conn.commit()
    conn.close()

@app.route("/")
def landing():
    return redirect(url_for("signup_page"))

@app.route("/signup")
def signup_page():
    return render_template("register.html")

@app.route("/signup/create", methods=["POST"])
def signup_create():
    handle = request.form.get("username", "").strip()
    passcode = request.form.get("password", "").strip()

    if not handle or not passcode:
        flash("Please enter a username and password.")
        return redirect(url_for("signup_page"))

    exists = db_one("SELECT id FROM users WHERE username=?", (handle,))
    if exists:
        flash("That username is already taken. Try another one.")
        return redirect(url_for("signup_page"))

    db_run("INSERT INTO users (username, password) VALUES (?, ?)", (handle, passcode))

    return redirect(url_for("about_you", handle=handle))

@app.route("/about-you/<handle>", methods=["GET", "POST"])
def about_you(handle):
    user = db_one("SELECT id FROM users WHERE username=?", (handle,))
    if not user:
        flash("User not found. Please sign up again.")
        return redirect(url_for("signup_page"))

    if request.method == "POST":
        first = request.form.get("firstname", "").strip()
        last = request.form.get("lastname", "").strip()
        email = request.form.get("email", "").strip()
        addr = request.form.get("address", "").strip()

        db_run(
            "UPDATE users SET firstname=?, lastname=?, email=?, address=? WHERE username=?",
            (first, last, email, addr, handle),
        )

        return redirect(url_for("profile_card", handle=handle))

    return render_template("details.html", username=handle)

@app.route("/card/<handle>", methods=["GET", "POST"])
def profile_card(handle):
    row = db_one(
        "SELECT username, firstname, lastname, email, address FROM users WHERE username=?",
        (handle,),
    )
    if not row:
        flash("User not found.")
        return redirect(url_for("signup_page"))

    saved_txt = os.path.join(UPLOAD_BOX, f"{handle}_limerick.txt")
    has_file = os.path.exists(saved_txt)
    wc = None

    if request.method == "POST":
        f = request.files.get("file")
        if not f or f.filename == "":
            flash("Choose Limerick.txt to upload.")
            return redirect(url_for("profile_card", handle=handle))

        f.save(saved_txt)

        with open(saved_txt, "r", encoding="utf-8", errors="ignore") as fh:
            text = fh.read()
        wc = len(text.split())
        has_file = True

        return render_template("profile.html", user=row, word_count=wc, has_file=has_file)

    if has_file:
        with open(saved_txt, "r", encoding="utf-8", errors="ignore") as fh:
            text = fh.read()
        wc = len(text.split())

    return render_template("profile.html", user=row, word_count=wc, has_file=has_file)

@app.route("/signin", methods=["GET", "POST"])
def signin():
    if request.method == "POST":
        handle = request.form.get("username", "").strip()
        passcode = request.form.get("password", "").strip()

        row = db_one("SELECT password FROM users WHERE username=?", (handle,))
        if not row:
            flash("No account with that username.")
            return redirect(url_for("signin"))

        if passcode != row[0]:
            flash("Wrong password.")
            return redirect(url_for("signin"))

        return redirect(url_for("profile_card", handle=handle))

    return render_template("login.html")

@app.route("/download/<handle>")
def download(handle):
    saved_txt = os.path.join(UPLOAD_BOX, f"{handle}_limerick.txt")
    if not os.path.exists(saved_txt):
        flash("No file uploaded yet.")
        return redirect(url_for("profile_card", handle=handle))

    return send_file(saved_txt, as_attachment=True, download_name="Limerick.txt")
