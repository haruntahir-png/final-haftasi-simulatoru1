# app.py
import sqlite3
from flask import Flask, session, render_template, redirect, url_for, request
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", os.urandom(24))
DB_PATH = "game.db"

# ---------- Database ----------
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            score INTEGER,
            date TEXT
        )
        """
    )
    conn.commit()
    conn.close()

def save_score_to_db(name, score):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO scores (name, score, date) VALUES (?, ?, ?)", (name, score, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()

def get_top_scores(limit=10):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT name, score, date FROM scores ORDER BY score DESC LIMIT ?", (limit,))
    rows = c.fetchall()
    conn.close()
    return rows

# ---------- Game Logic ----------
def init_game():
    session["gpa"] = 50
    session["energy"] = 100
    session["sanity"] = 100
    session["money"] = 500
    session["day"] = 1
    session["log"] = ["Yeni oyun başladı! Final haftası hayallerle karışık..."]
    session["game_over"] = False
    session["game_win"] = False
    session["saved"] = False

def clamp(val, mn, mx):
    return max(mn, min(mx, val))

def calc_score():
    gpa = session.get("gpa", 0)
    energy = session.get("energy", 0)
    sanity = session.get("sanity", 0)
    money = session.get("money", 0)
    # Basit karışık bir puanlama formülü
    score = int(gpa + energy * 0.5 + sanity * 0.5 + money * 0.1)
    return score

def add_log(msg):
    log = session.get("log", [])
    log.insert(0, f"[Gün {session.get('day',1)}] {msg}")
    # limit log length
    session["log"] = log[:50]

def check_end_conditions():
    if session["energy"] <= 0:
        add_log("Enerjin sıfırladı, yerde serilmiş vaziyettesin. (Game Over)")
        session["game_over"] = True
    if session["sanity"] <= 0:
        add_log("Akıl sağlığın tükendi, okulu bırakırsın... (Game Over)")
        session["game_over"] = True
    if session["day"] > 7:
        # Haftayı bitirdin; GPA kontrolü
        if session["gpa"] >= 60:
            add_log("Final haftasını atlattın! Tebrikler, hayatta kaldın 🎉")
            session["game_win"] = True
        else:
            add_log("Haftayı tamamladın ama not ortalaman yeterli değil... (Game Over)")
            session["game_over"] = True

# ---------- Routes ----------
@app.route("/", methods=["GET", "POST"])
def index():
    if "gpa" not in session:
        init_game()
    if request.method == "POST":
        # Skor kaydetme
        name = request.form.get("name", "").strip()
        if name:
            score = calc_score()
            save_score_to_db(name, score)
            session["saved"] = True
            add_log(f"{name} kaydı yapıldı! Puanın: {score}")
        return redirect(url_for("index"))

    # prepare UI values
    gpa = session["gpa"]
    energy = session["energy"]
    sanity = session["sanity"]
    money = session["money"]
    day = session["day"]
    log = session["log"]
    top_scores = get_top_scores()

    # percents for bars
    gpa_pct = clamp(gpa, 0, 100)
    energy_pct = clamp(energy, 0, 100)
    sanity_pct = clamp(sanity, 0, 100)
    money_pct = clamp((money / 1000.0) * 100, 0, 100)  # assume 1000TL is 100%

    return render_template(
        "index.html",
        gpa=gpa,
        energy=energy,
        sanity=sanity,
        money=money,
        day=day,
        log=log,
        game_over=session.get("game_over", False),
        game_win=session.get("game_win", False),
        saved=session.get("saved", False),
        gpa_pct=gpa_pct,
        energy_pct=energy_pct,
        sanity_pct=sanity_pct,
        money_pct=money_pct,
        top_scores=top_scores,
        final_score=calc_score()
    )

@app.route("/action/<action_name>", methods=["GET", "POST"])
def action(action_name):
    if "gpa" not in session:
        init_game()
    if session.get("game_over") or session.get("game_win"):
        return redirect(url_for("index"))

    # Actions
    if action_name == "study":
        session["gpa"] = session["gpa"] + 5
        session["energy"] = session["energy"] - 20
        session["sanity"] = session["sanity"] - 10
        add_log("Ders çalıştın: Notun biraz yükseldi ama gözlerin karardı 😵‍💫")
    elif action_name == "all_nighter":
        session["gpa"] = session["gpa"] + 15
        session["energy"] = session["energy"] - 50
        session["sanity"] = session["sanity"] - 30
        add_log("Kütüphanede sabahladın: Hoca sınavı anlattı sandın, aslında çay saatiydi ☕")
    elif action_name == "coffee":
        session["energy"] = session["energy"] + 20
        session["money"] = session["money"] - 50
        add_log("Kahve içtin: Eller titriyor ama enerji var! ☕️")
    elif action_name == "play_cards":
        session["sanity"] = session["sanity"] + 20
        session["energy"] = session["energy"] - 15
        session["money"] = session["money"] - 50
        add_log("Arkadaşlarla batak: Güldünüz, unutmaya çalıştınız ama kalan paraya gözyaşı... 🃏")
    elif action_name == "eat_noodle":
        session["energy"] = session["energy"] + 10
        session["money"] = session["money"] - 10
        add_log("Noodle yedin: Hem ucuz hem ruhani! 🍜")
    elif action_name == "sleep":
        session["energy"] = session["energy"] + 50
        session["sanity"] = session["sanity"] + 10
        session["day"] = session["day"] + 1
        add_log("Uyudun: Rüyanda bütün sorular kolaymış gibi geldi... (Gün ilerledi)")
    else:
        add_log("Bilinmeyen bir şey denedin (hata).")

    # clamps
    session["gpa"] = clamp(session["gpa"], 0, 150)  # Allow above 100 slightly
    session["energy"] = clamp(session["energy"], -9999, 200)
    session["sanity"] = clamp(session["sanity"], -9999, 200)

    check_end_conditions()
    return redirect(url_for("index"))

@app.route("/reset")
def reset():
    init_game()
    return redirect(url_for("index"))

# ---------- Start ----------
if __name__ == "__main__":
    init_db()
    app.run(debug=True)