"""
College Smart AI Support Chatbot System
Flask backend with Groq AI + NLP-powered ticket classification
"""

import os
import json
from datetime import datetime
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from flask_mysqldb import MySQL
from dotenv import load_dotenv

from nlp_processor import classify_issue, extract_keywords

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "college-chatbot-secret-2025")

# ─── MySQL Configuration ───────────────────────────────────────────────────────
app.config["MYSQL_HOST"]        = os.getenv("MYSQL_HOST", "localhost")
app.config["MYSQL_USER"]        = os.getenv("MYSQL_USER", "root")
app.config["MYSQL_PASSWORD"]    = os.getenv("MYSQL_PASSWORD", "")
app.config["MYSQL_DB"]          = os.getenv("MYSQL_DB", "college_chatbot")
app.config["MYSQL_CURSORCLASS"] = "DictCursor"

mysql = MySQL(app)

# ─── Groq Client Setup ─────────────────────────────────────────────────────────
groq_client = None

def get_groq_client():
    global groq_client
    if groq_client is None:
        try:
            from groq import Groq
            api_key = os.getenv("GROQ_API_KEY")
            if not api_key:
                return None
            groq_client = Groq(api_key=api_key)
        except Exception as e:
            print(f"Groq init error: {e}")
            return None
    return groq_client


# ─── Auth Decorators ────────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        if session.get("role") != "admin":
            flash("Admin access required.", "danger")
            return redirect(url_for("chat"))
        return f(*args, **kwargs)
    return decorated


def super_admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        if session.get("role") != "super_admin":
            flash("Super Admin access required.", "danger")
            return redirect(url_for("chat"))
        return f(*args, **kwargs)
    return decorated


# ─── DB Init ──────────────────────────────────────────────────────────────────
def init_db():
    cur = mysql.connection.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            roll_number VARCHAR(50) UNIQUE,
            email VARCHAR(100) UNIQUE NOT NULL,
            mobile VARCHAR(15),
            department VARCHAR(100),
            year VARCHAR(10),
            username VARCHAR(50) UNIQUE NOT NULL,
            password VARCHAR(255) NOT NULL,
            role ENUM('student','admin','super_admin') DEFAULT 'student',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            id INT AUTO_INCREMENT PRIMARY KEY,
            ticket_id VARCHAR(20) UNIQUE NOT NULL,
            user_id INT NOT NULL,
            student_name VARCHAR(100),
            roll_number VARCHAR(50),
            email VARCHAR(100),
            mobile VARCHAR(15),
            issue_description TEXT NOT NULL,
            ai_solution TEXT,
            category VARCHAR(100),
            department VARCHAR(100),
            priority ENUM('Low','Medium','High','Critical') DEFAULT 'Medium',
            status ENUM('Open','In Progress','Resolved','Closed') DEFAULT 'Open',
            keywords VARCHAR(255),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Default super admin
    cur.execute("SELECT id FROM users WHERE username='superadmin'")
    if not cur.fetchone():
        import hashlib
        pwd = hashlib.sha256("Super@123@890".encode()).hexdigest()
        cur.execute("""
            INSERT INTO users (name, email, username, password, role, department)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, ("Super Admin", "superadmin@college.edu", "superadmin", pwd, "super_admin", "ALL"))

    # Default admin
    cur.execute("SELECT id FROM users WHERE username='admin'")
    if not cur.fetchone():
        import hashlib
        pwd = hashlib.sha256("admin@456@701".encode()).hexdigest()
        cur.execute("""
            INSERT INTO users (name, email, username, password, role, department)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, ("Administrator", "admin@college.edu", "admin", pwd, "admin", "IT Support"))

    mysql.connection.commit()
    cur.close()


def hash_password(password: str) -> str:
    import hashlib
    return hashlib.sha256(password.encode()).hexdigest()


def generate_ticket_id() -> str:
    import random
    return f"TKT-{datetime.now().strftime('%y%m%d')}-{random.randint(100, 999)}"


# ─── AI Response ──────────────────────────────────────────────────────────────
def get_ai_response(message: str, nlp_solution: str, category: str) -> str:
    """Get response from Groq AI, strictly college support only."""
    client = get_groq_client()

    if client:
        try:
            system_prompt = """You are a strict college support assistant.
You ONLY answer questions related to college issues such as:
WiFi, hostel, fees, exams, results, library, transport, placement,
medical, sports, portal login, scholarship, canteen, or administration.

If the student asks ANYTHING outside these college topics (general knowledge,
coding help, personal advice, jokes, news, etc.), respond EXACTLY with:
"I can only help with college-related issues. Please describe a problem
related to WiFi, hostel, fees, exams, library, transport, placement,
medical, sports, portal, scholarship, or canteen."

For valid college issues, give a helpful, empathetic solution under 150 words."""

            response = client.chat.completions.create(
                model="llama3-8b-8192",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": message}
                ],
                max_tokens=300,
                temperature=0.4
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"Groq error: {e}")

    return nlp_solution


# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    if "user_id" in session:
        if session.get("role") == "super_admin":
            return redirect(url_for("super_dashboard"))
        if session.get("role") == "admin":
            return redirect(url_for("dashboard"))
        return redirect(url_for("chat"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if not username or not password:
            flash("Please fill all fields.", "danger")
            return render_template("login.html")

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE username=%s", (username,))
        user = cur.fetchone()
        cur.close()

        if user and user["password"] == hash_password(password):
            session["user_id"]    = user["id"]
            session["username"]   = user["username"]
            session["name"]       = user["name"]
            session["role"]       = user["role"]
            session["email"]      = user["email"]
            session["department"] = user.get("department", "")

            if user["role"] == "super_admin":
                return redirect(url_for("super_dashboard"))
            elif user["role"] == "admin":
                return redirect(url_for("dashboard"))
            else:
                return redirect(url_for("chat"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name     = request.form.get("name", "").strip()
        roll     = request.form.get("roll_number", "").strip()
        email    = request.form.get("email", "").strip()
        mobile   = request.form.get("mobile", "").strip()
        dept     = request.form.get("department", "").strip()
        year     = request.form.get("year", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if not all([name, email, username, password]):
            flash("Name, email, username and password are required.", "danger")
            return render_template("register.html")

        try:
            cur = mysql.connection.cursor()
            cur.execute("""
                INSERT INTO users (name, roll_number, email, mobile, department, year, username, password, role)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'student')
            """, (name, roll, email, mobile, dept, year, username, hash_password(password)))
            mysql.connection.commit()
            cur.close()
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))
        except Exception as e:
            flash("Username or email already exists.", "danger")

    return render_template("register.html")


@app.route("/chat")
@login_required
def chat():
    return render_template("index.html",
                           name=session.get("name"),
                           username=session.get("username"))


@app.route("/api/chat", methods=["POST"])
@login_required
def api_chat():
    data    = request.get_json()
    message = (data or {}).get("message", "").strip()

    if not message:
        return jsonify({"error": "Empty message"}), 400

    category, department, priority, nlp_solution = classify_issue(message)
    keywords = extract_keywords(message)

    if category == "General":
        return jsonify({
            "response":   "I can only help with college-related issues. Please describe a problem related to WiFi, hostel, fees, exams, library, transport, placement, medical, sports, portal, scholarship, or canteen. 🎓",
            "category":   "General",
            "department": "Administration",
            "priority":   "Low",
            "keywords":   keywords
        })

    ai_response = get_ai_response(message, nlp_solution, category)

    return jsonify({
        "response":   ai_response,
        "category":   category,
        "department": department,
        "priority":   priority,
        "keywords":   keywords
    })


@app.route("/api/create_ticket", methods=["POST"])
@login_required
def create_ticket():
    data        = request.get_json()
    issue       = (data or {}).get("issue", "").strip()
    ai_solution = (data or {}).get("ai_solution", "").strip()

    if not issue:
        return jsonify({"error": "Issue is required"}), 400

    category, department, priority, _ = classify_issue(issue)
    keywords = ", ".join(extract_keywords(issue))

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM users WHERE id=%s", (session["user_id"],))
    user = cur.fetchone()

    ticket_id = generate_ticket_id()

    cur.execute("""
        INSERT INTO tickets
        (ticket_id, user_id, student_name, roll_number, email, mobile,
         issue_description, ai_solution, category, department, priority, keywords)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        ticket_id,
        session["user_id"],
        user["name"],
        user.get("roll_number", ""),
        user["email"],
        user.get("mobile", ""),
        issue,
        ai_solution,
        category,
        department,
        priority,
        keywords
    ))
    mysql.connection.commit()
    cur.close()

    return jsonify({
        "ticket_id":  ticket_id,
        "department": department,
        "priority":   priority,
        "category":   category
    })


@app.route("/my-tickets")
@login_required
def my_tickets():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM tickets WHERE user_id=%s ORDER BY created_at DESC", (session["user_id"],))
    tickets = cur.fetchall()
    cur.close()
    return render_template("my_tickets.html", tickets=tickets, name=session.get("name"))


# ─── Admin Dashboard (Department Filtered) ────────────────────────────────────
@app.route("/dashboard")
@admin_required
def dashboard():
    cur = mysql.connection.cursor()
    admin_dept = session.get("department")

    cur.execute("SELECT * FROM tickets WHERE department=%s ORDER BY created_at DESC", (admin_dept,))
    tickets = cur.fetchall()

    cur.execute("SELECT COUNT(*) as total FROM tickets WHERE department=%s", (admin_dept,))
    total = cur.fetchone()["total"]

    cur.execute("SELECT COUNT(*) as c FROM tickets WHERE status='Open' AND department=%s", (admin_dept,))
    open_count = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM tickets WHERE status='Resolved' AND department=%s", (admin_dept,))
    resolved_count = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM tickets WHERE priority='High' AND status='Open' AND department=%s", (admin_dept,))
    high_priority = cur.fetchone()["c"]

    cur.execute("SELECT department, COUNT(*) as count FROM tickets WHERE department=%s GROUP BY department", (admin_dept,))
    dept_stats = cur.fetchall()

    cur.execute("SELECT COUNT(*) as c FROM users WHERE role='student'")
    total_students = cur.fetchone()["c"]

    cur.close()

    return render_template("dashboard.html",
                           tickets=tickets,
                           total=total,
                           open_count=open_count,
                           resolved_count=resolved_count,
                           high_priority=high_priority,
                           dept_stats=dept_stats,
                           total_students=total_students)


# ─── Super Admin Dashboard (All Tickets) ──────────────────────────────────────
@app.route("/super-dashboard")
@super_admin_required
def super_dashboard():
    cur = mysql.connection.cursor()

    cur.execute("SELECT * FROM tickets ORDER BY created_at DESC")
    tickets = cur.fetchall()

    cur.execute("SELECT * FROM users WHERE role='admin' ORDER BY department")
    admins = cur.fetchall()

    cur.execute("SELECT COUNT(*) as total FROM tickets")
    total = cur.fetchone()["total"]

    cur.execute("SELECT COUNT(*) as c FROM tickets WHERE status='Open'")
    open_count = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM tickets WHERE status='Resolved'")
    resolved_count = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM tickets WHERE priority='High' AND status='Open'")
    high_priority = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) as c FROM users WHERE role='student'")
    total_students = cur.fetchone()["c"]

    cur.execute("SELECT department, COUNT(*) as count FROM tickets GROUP BY department ORDER BY count DESC")
    dept_stats = cur.fetchall()

    cur.close()

    return render_template("super_dashboard.html",
                           tickets=tickets,
                           admins=admins,
                           total=total,
                           open_count=open_count,
                           resolved_count=resolved_count,
                           high_priority=high_priority,
                           total_students=total_students,
                           dept_stats=dept_stats)


# ─── Create Department Admin ──────────────────────────────────────────────────
@app.route("/create-admin", methods=["GET", "POST"])
@super_admin_required
def create_admin():
    if request.method == "POST":
        name       = request.form.get("name", "").strip()
        email      = request.form.get("email", "").strip()
        username   = request.form.get("username", "").strip()
        password   = request.form.get("password", "").strip()
        department = request.form.get("department", "").strip()

        if not all([name, email, username, password, department]):
            flash("All fields are required.", "danger")
            return render_template("create_admin.html")

        try:
            cur = mysql.connection.cursor()
            cur.execute("""
                INSERT INTO users (name, email, username, password, role, department)
                VALUES (%s, %s, %s, %s, 'admin', %s)
            """, (name, email, username, hash_password(password), department))
            mysql.connection.commit()
            cur.close()
            flash(f"Admin for {department} created successfully!", "success")
            return redirect(url_for("super_dashboard"))
        except Exception as e:
            flash("Username or email already exists.", "danger")

    return render_template("create_admin.html")


# ─── Delete Department Admin ──────────────────────────────────────────────────
@app.route("/delete-admin/<int:admin_id>", methods=["POST"])
@super_admin_required
def delete_admin(admin_id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM users WHERE id=%s AND role='admin'", (admin_id,))
    mysql.connection.commit()
    cur.close()
    flash("Admin deleted successfully.", "success")
    return redirect(url_for("super_dashboard"))


# ─── Update Ticket Status ─────────────────────────────────────────────────────
@app.route("/api/update_ticket", methods=["POST"])
@login_required
def update_ticket():
    data      = request.get_json()
    ticket_id = data.get("ticket_id")
    status    = data.get("status")

    valid_statuses = ["Open", "In Progress", "Resolved", "Closed"]
    if status not in valid_statuses:
        return jsonify({"error": "Invalid status"}), 400

    cur = mysql.connection.cursor()
    cur.execute("UPDATE tickets SET status=%s WHERE ticket_id=%s", (status, ticket_id))
    mysql.connection.commit()
    cur.close()

    return jsonify({"success": True})


# ─── Logout ───────────────────────────────────────────────────────────────────
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


# ─── Run ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    with app.app_context():
        try:
            init_db()
            print("✅ Database initialized successfully")
        except Exception as e:
            print(f"⚠️  DB init error (check MySQL): {e}")
    app.run(debug=True, use_reloader=False)