from flask import Flask, render_template, request
from flask import redirect, url_for
import sqlite3
from pathlib import Path
from datetime import datetime
from ai_model import predict_match

app = Flask(__name__)

DB = Path(__file__).with_name("foodshare.db")


# Database connection
def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


# Create database table
def init_db():

    with get_db() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS donations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                donor TEXT NOT NULL,
                food TEXT NOT NULL,
                quantity TEXT NOT NULL,
                location TEXT NOT NULL,
                pickup TEXT NOT NULL,
                status TEXT DEFAULT 'Available',
                ngo TEXT DEFAULT ''
            )
        """)


# Home page
@app.route("/")
def home():
    return render_template("index.html")


# Donate food
@app.route("/donate", methods=["GET", "POST"])
def donate():

    if request.method == "POST":

        donor = request.form["donor"].strip()
        food = request.form["food"].strip()
        quantity = request.form["quantity"].strip()
        location = request.form["location"].strip()
        pickup = request.form["pickup"]

        if not all([donor, food, quantity, location]):
            return "Please fill all fields.", 400

        try:
            if datetime.fromisoformat(pickup) <= datetime.now():
                return "Please select a future pickup time.", 400
        except ValueError:
            return "Invalid pickup time.", 400

        with get_db() as conn:

            conn.execute("""
                INSERT INTO donations
                (donor, food, quantity, location, pickup)
                VALUES (?, ?, ?, ?, ?)
            """, (
                donor,
                food,
                quantity,
                location,
                pickup
            ))

        return redirect(url_for("donations"))

    return render_template("donate.html")


# View donations
@app.route("/donations")
def donations():

    with get_db() as conn:

        data = conn.execute("""
            SELECT * FROM donations
            ORDER BY id DESC
        """).fetchall()

    return render_template(
        "donations.html",
        donations=data
    )


# Claim food
@app.route("/claim/<int:id>", methods=["POST"])
def claim(id):

    ngo = request.form["ngo"].strip()

    if ngo:

        with get_db() as conn:

            donation = conn.execute("""
                SELECT * FROM donations
                WHERE id = ? AND status = 'Available'
            """, (id,)).fetchone()

            if donation:

                try:
                    pickup = datetime.fromisoformat(
                        donation["pickup"]
                    )
                except ValueError:
                    return "Invalid pickup time.", 400

                if pickup <= datetime.now():
                    return "Pickup time has passed.", 400

                conn.execute("""
                    UPDATE donations
                    SET status = 'Claimed', ngo = ?
                    WHERE id = ?
                    AND status = 'Available'
                """, (ngo, id))

    return redirect(url_for("donations"))


# AI recommendation
@app.route("/recommend", methods=["GET", "POST"])
def recommend():

    results = []
    searched = False

    if request.method == "POST":

        searched = True

        area = request.form["area"].strip().lower()

        try:
            needed = int(request.form["needed"])

            if needed <= 0:
                return "Enter a valid meal quantity.", 400

        except ValueError:
            return "Invalid quantity.", 400

        with get_db() as conn:

            data = conn.execute("""
                SELECT * FROM donations
                WHERE status = 'Available'
            """).fetchall()

        now = datetime.now()

        for d in data:

            try:
                pickup = datetime.fromisoformat(
                    d["pickup"]
                )

                hours = (
                    pickup - now
                ).total_seconds() / 3600

                if hours <= 0:
                    continue

                # Quantity is stored as a number
                quantity = int(d["quantity"].split()[0])

                location_match = int(
                    area in d["location"].lower()
                )

                quantity_ratio = quantity / needed

                score = predict_match(
                    location_match,
                    quantity_ratio,
                    hours
                )

                results.append({
                    "donation": d,
                    "score": score,
                    "hours": round(hours, 1),
                    "location_match": location_match,
                    "enough": quantity >= needed
                })

            except (ValueError, ZeroDivisionError):
                continue

        results.sort(
            key=lambda item: item["score"],
            reverse=True
        )

    return render_template(
        "recommend.html",
        results=results,
        searched=searched
    )


# Statistics dashboard
@app.route("/dashboard")
def dashboard():

    with get_db() as conn:

        total = conn.execute("""
            SELECT COUNT(*) FROM donations
        """).fetchone()[0]

        available = conn.execute("""
            SELECT COUNT(*) FROM donations
            WHERE status = 'Available'
        """).fetchone()[0]

        claimed = conn.execute("""
            SELECT COUNT(*) FROM donations
            WHERE status = 'Claimed'
        """).fetchone()[0]

    return render_template(
        "dashboard.html",
        total=total,
        available=available,
        claimed=claimed
    )


# Start application
if __name__ == "__main__":

    init_db()

    app.run(debug=True)