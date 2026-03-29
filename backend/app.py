from flask import Flask, request, jsonify
from flask_cors import CORS
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
CORS(app)

DB_NAME = "water_delivery.db"


def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            balance REAL NOT NULL DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS storage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            current_level INTEGER NOT NULL,
            capacity INTEGER NOT NULL,
            last_updated TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS topups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS water_usage (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            liters_used INTEGER NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    # seed demo storage rows if empty
    existing = cursor.execute("SELECT COUNT(*) as count FROM storage").fetchone()["count"]
    if existing == 0:
        cursor.execute("""
            INSERT INTO storage (company_name, current_level, capacity, last_updated)
            VALUES (?, ?, ?, ?)
        """, ("Demo Corporate Ltd", 700, 1000, datetime.utcnow().isoformat()))

        cursor.execute("""
            INSERT INTO storage (company_name, current_level, capacity, last_updated)
            VALUES (?, ?, ?, ?)
        """, ("Blue Office Group", 450, 1000, datetime.utcnow().isoformat()))

    conn.commit()
    conn.close()


@app.route("/")
def home():
    return jsonify({"message": "Water Delivery Flask API is running"})


@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json()

    company_name = data.get("company_name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not company_name or not email or not password:
        return jsonify({"error": "company_name, email and password are required"}), 400

    password_hash = generate_password_hash(password)

    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO users (company_name, email, password_hash, balance)
            VALUES (?, ?, ?, ?)
        """, (company_name, email, password_hash, 0))
        conn.commit()

        user_id = cursor.lastrowid

        # create storage record for the company if it doesn't exist
        existing_storage = cursor.execute(
            "SELECT * FROM storage WHERE company_name = ?",
            (company_name,)
        ).fetchone()

        if existing_storage is None:
            cursor.execute("""
                INSERT INTO storage (company_name, current_level, capacity, last_updated)
                VALUES (?, ?, ?, ?)
            """, (company_name, 800, 1000, datetime.utcnow().isoformat()))
            conn.commit()

        conn.close()

        return jsonify({
            "message": "User registered successfully",
            "user": {
                "id": user_id,
                "company_name": company_name,
                "email": email,
                "balance": 0
            }
        }), 201

    except sqlite3.IntegrityError:
        return jsonify({"error": "Email already exists"}), 409


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    conn = get_db_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE email = ?",
        (email,)
    ).fetchone()
    conn.close()

    if user is None or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password"}), 401

    return jsonify({
        "message": "Login successful",
        "user": {
            "id": user["id"],
            "company_name": user["company_name"],
            "email": user["email"],
            "balance": user["balance"]
        }
    })


@app.route("/api/topup", methods=["POST"])
def topup():
    data = request.get_json()

    user_id = data.get("user_id")
    amount = data.get("amount")

    if not user_id or amount is None:
        return jsonify({"error": "user_id and amount are required"}), 400

    try:
        amount = float(amount)
    except ValueError:
        return jsonify({"error": "Amount must be a number"}), 400

    if amount <= 0:
        return jsonify({"error": "Amount must be greater than 0"}), 400

    conn = get_db_connection()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()

    if user is None:
        conn.close()
        return jsonify({"error": "User not found"}), 404

    new_balance = user["balance"] + amount

    conn.execute(
        "UPDATE users SET balance = ? WHERE id = ?",
        (new_balance, user_id)
    )
    conn.execute("""
        INSERT INTO topups (user_id, amount, created_at)
        VALUES (?, ?, ?)
    """, (user_id, amount, datetime.utcnow().isoformat()))
    conn.commit()

    updated_user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()

    return jsonify({
        "message": "Top-up successful",
        "balance": updated_user["balance"]
    })


@app.route("/api/storage/<company_name>", methods=["GET"])
def get_storage(company_name):
    conn = get_db_connection()
    storage = conn.execute(
        "SELECT * FROM storage WHERE company_name = ?",
        (company_name,)
    ).fetchone()
    conn.close()

    if storage is None:
        return jsonify({"error": "Storage not found"}), 404

    return jsonify({
        "company_name": storage["company_name"],
        "current_level": storage["current_level"],
        "capacity": storage["capacity"],
        "percentage": round((storage["current_level"] / storage["capacity"]) * 100, 1),
        "last_updated": storage["last_updated"]
    })


@app.route("/api/use-water", methods=["POST"])
def use_water():
    data = request.get_json()

    company_name = data.get("company_name", "").strip()
    liters_used = data.get("liters_used")

    if not company_name or liters_used is None:
        return jsonify({"error": "company_name and liters_used are required"}), 400

    try:
        liters_used = int(liters_used)
    except ValueError:
        return jsonify({"error": "liters_used must be an integer"}), 400

    if liters_used <= 0:
        return jsonify({"error": "liters_used must be greater than 0"}), 400

    conn = get_db_connection()
    storage = conn.execute(
        "SELECT * FROM storage WHERE company_name = ?",
        (company_name,)
    ).fetchone()

    if storage is None:
        conn.close()
        return jsonify({"error": "Storage not found"}), 404

    if storage["current_level"] < liters_used:
        conn.close()
        return jsonify({"error": "Not enough water in storage"}), 400

    new_level = storage["current_level"] - liters_used

    conn.execute("""
        UPDATE storage
        SET current_level = ?, last_updated = ?
        WHERE company_name = ?
    """, (new_level, datetime.utcnow().isoformat(), company_name))

    conn.execute("""
        INSERT INTO water_usage (company_name, liters_used, created_at)
        VALUES (?, ?, ?)
    """, (company_name, liters_used, datetime.utcnow().isoformat()))

    conn.commit()

    updated_storage = conn.execute(
        "SELECT * FROM storage WHERE company_name = ?",
        (company_name,)
    ).fetchone()
    conn.close()

    return jsonify({
        "message": "Water usage recorded",
        "current_level": updated_storage["current_level"],
        "capacity": updated_storage["capacity"],
        "percentage": round((updated_storage["current_level"] / updated_storage["capacity"]) * 100, 1)
    })


@app.route("/api/refill", methods=["POST"])
def refill():
    data = request.get_json()

    company_name = data.get("company_name", "").strip()
    refill_amount = data.get("refill_amount")

    if not company_name or refill_amount is None:
        return jsonify({"error": "company_name and refill_amount are required"}), 400

    try:
        refill_amount = int(refill_amount)
    except ValueError:
        return jsonify({"error": "refill_amount must be an integer"}), 400

    if refill_amount <= 0:
        return jsonify({"error": "refill_amount must be greater than 0"}), 400

    conn = get_db_connection()
    storage = conn.execute(
        "SELECT * FROM storage WHERE company_name = ?",
        (company_name,)
    ).fetchone()

    if storage is None:
        conn.close()
        return jsonify({"error": "Storage not found"}), 404

    new_level = min(storage["current_level"] + refill_amount, storage["capacity"])

    conn.execute("""
        UPDATE storage
        SET current_level = ?, last_updated = ?
        WHERE company_name = ?
    """, (new_level, datetime.utcnow().isoformat(), company_name))
    conn.commit()

    updated_storage = conn.execute(
        "SELECT * FROM storage WHERE company_name = ?",
        (company_name,)
    ).fetchone()
    conn.close()

    return jsonify({
        "message": "Storage refilled",
        "current_level": updated_storage["current_level"],
        "capacity": updated_storage["capacity"],
        "percentage": round((updated_storage["current_level"] / updated_storage["capacity"]) * 100, 1)
    })


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5001)