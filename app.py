
from flask import Flask, request, redirect, session, render_template_string
import sqlite3
from datetime import date
from functools import wraps

app = Flask(__name__)
app.secret_key = "library_secret_key_2026"

DB = "library.db"


# DATABASE CONNECTION
def connect():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


# CREATE DATABASE TABLES
def init_db():
    con = connect()

    con.execute("""
        CREATE TABLE IF NOT EXISTS books(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            author TEXT NOT NULL,
            quantity INTEGER NOT NULL
        )
    """)

    con.execute("""
        CREATE TABLE IF NOT EXISTS issued(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            book_id INTEGER,
            student TEXT NOT NULL,
            issue_date TEXT,
            due_date TEXT,
            status TEXT DEFAULT 'Issued'
        )
    """)

    con.commit()
    con.close()


init_db()


# LOGIN REQUIRED
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "admin" not in session:
            return redirect("/")
        return f(*args, **kwargs)
    return wrapper


# COMMON HTML DESIGN
STYLE = """
<style>
* {
    box-sizing: border-box;
}
body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #f1f5f9;
    color: #1e293b;
}
.nav {
    background: #172554;
    padding: 18px 30px;
    color: white;
    display: flex;
    justify-content: space-between;
}
.nav a {
    color: white;
    text-decoration: none;
    margin-left: 18px;
}
.container {
    max-width: 1100px;
    margin: 30px auto;
    padding: 20px;
}
.card {
    background: white;
    padding: 22px;
    border-radius: 12px;
    box-shadow: 0 3px 12px #00000012;
    margin-bottom: 20px;
}
.stats {
    display: grid;
    grid-template-columns: repeat(auto-fit,minmax(180px,1fr));
    gap: 18px;
}
.stat {
    background: white;
    padding: 24px;
    border-radius: 12px;
    border-left: 5px solid #2563eb;
}
.stat h2 {
    font-size: 30px;
    margin: 10px 0;
}
input {
    width: 100%;
    padding: 12px;
    margin: 8px 0 15px;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
}
button, .btn {
    background: #2563eb;
    color: white;
    border: none;
    padding: 11px 18px;
    border-radius: 7px;
    cursor: pointer;
    text-decoration: none;
    display: inline-block;
}
.danger {
    background: #dc2626;
}
.green {
    background: #15803d;
}
table {
    width: 100%;
    border-collapse: collapse;
    background: white;
}
th, td {
    padding: 13px;
    border-bottom: 1px solid #e2e8f0;
    text-align: left;
}
th {
    background: #dbeafe;
}
.login {
    width: 350px;
    max-width: 90%;
    margin: 100px auto;
}
h1, h2 {
    color: #172554;
}
.msg {
    color: #dc2626;
    font-weight: bold;
}
@media(max-width:600px) {
    .nav { flex-wrap: wrap; gap: 12px; }
    .container { padding: 12px; }
    table { font-size: 12px; }
}
</style>
"""


# LOGIN PAGE
@app.route("/", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "admin123":
            session["admin"] = username
            return redirect("/dashboard")

        return render_template_string(LOGIN_HTML, error="Invalid username or password")

    return render_template_string(LOGIN_HTML, error="")


LOGIN_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Library Admin Login</title>
""" + STYLE + """
</head>
<body>
<div class="login card">
    <center>
        <h1>📚 Library Manager</h1>
        <p>Admin Login Portal</p>
    </center>

    <form method="POST">
        <label>Username</label>
        <input name="username" placeholder="Enter username" required>

        <label>Password</label>
        <input type="password" name="password"
               placeholder="Enter password" required>

        <p class="msg">{{error}}</p>
        <button style="width:100%">Login</button>
    </form>
</div>
</body>
</html>
"""


# DASHBOARD
@app.route("/dashboard")
@login_required
def dashboard():

    con = connect()

    total = con.execute(
        "SELECT COALESCE(SUM(quantity),0) FROM books"
    ).fetchone()[0]

    issued = con.execute(
        "SELECT COUNT(*) FROM issued WHERE status='Issued'"
    ).fetchone()[0]

    returned = con.execute(
        "SELECT COUNT(*) FROM issued WHERE status='Returned'"
    ).fetchone()[0]

    overdue = con.execute("""
        SELECT COUNT(*) FROM issued
        WHERE status='Issued' AND due_date < ?
    """, (str(date.today()),)).fetchone()[0]

    con.close()

    return render_template_string(DASHBOARD_HTML,
        total=total,
        issued=issued,
        returned=returned,
        overdue=overdue
    )


DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Library Dashboard</title>
""" + STYLE + """
</head>
<body>

<div class="nav">
    <b>📚 Library Manager</b>
    <div>
        <a href="/dashboard">Dashboard</a>
        <a href="/books">Books</a>
        <a href="/issue">Issue Book</a>
        <a href="/records">Records</a>
        <a href="/logout">Logout</a>
    </div>
</div>

<div class="container">
    <h1>Welcome, Admin 👋</h1>
    <p>Library Management Dashboard</p>

    <div class="stats">
        <div class="stat">
            <p>Total Books</p>
            <h2>{{total}}</h2>
        </div>
        <div class="stat">
            <p>Issued Books</p>
            <h2>{{issued}}</h2>
        </div>
        <div class="stat">
            <p>Returned Books</p>
            <h2>{{returned}}</h2>
        </div>
        <div class="stat">
            <p>Overdue Books</p>
            <h2 style="color:red">{{overdue}}</h2>
        </div>
    </div>

    <div class="card">
        <h2>Quick Actions</h2>
        <a class="btn" href="/books">Manage Books</a>
        <a class="btn green" href="/issue">Issue Book</a>
        <a class="btn" href="/records">View Records</a>
    </div>
</div>

</body>
</html>
"""


# ADD AND DISPLAY BOOKS
@app.route("/books", methods=["GET", "POST"])
@login_required
def books():

    con = connect()
    message = ""

    if request.method == "POST":
        title = request.form["title"]
        author = request.form["author"]
        quantity = request.form["quantity"]

        try:
            quantity = int(quantity)

            if quantity <= 0:
                raise ValueError

            con.execute("""
                INSERT INTO books(title,author,quantity)
                VALUES(?,?,?)
            """, (title, author, quantity))

            con.commit()
            message = "Book added successfully!"

        except ValueError:
            message = "Enter a valid positive quantity!"

    data = con.execute("SELECT * FROM books").fetchall()
    con.close()

    return render_template_string(BOOK_HTML,
        books=data, message=message)


BOOK_HTML = """
<!DOCTYPE html>
<html>
<head><title>Manage Books</title>
""" + STYLE + """
</head>
<body>
<div class="nav">
    <b>📚 Library Manager</b>
    <a href="/dashboard">Dashboard</a>
</div>

<div class="container">
    <div class="card">
        <h1>Add New Book</h1>
        <p class="msg">{{message}}</p>

        <form method="POST">
            <label>Book Name</label>
            <input name="title" required>

            <label>Author Name</label>
            <input name="author" required>

            <label>Quantity</label>
            <input type="number" name="quantity" min="1" required>

            <button>Add Book</button>
        </form>
    </div>

    <div class="card">
        <h2>Available Books</h2>
        <table>
            <tr>
                <th>ID</th>
                <th>Book</th>
                <th>Author</th>
                <th>Quantity</th>
            </tr>
            {% for b in books %}
            <tr>
                <td>{{b.id}}</td>
                <td>{{b.title}}</td>
                <td>{{b.author}}</td>
                <td>{{b.quantity}}</td>
            </tr>
            {% endfor %}
        </table>
    </div>
</div>
</body>
</html>
"""


# ISSUE BOOK
@app.route("/issue", methods=["GET", "POST"])
@login_required
def issue():

    con = connect()
    message = ""

    if request.method == "POST":

        book_id = request.form["book_id"]
        student = request.form["student"]
        due_date = request.form["due_date"]

        book = con.execute(
            "SELECT * FROM books WHERE id=?",
            (book_id,)
        ).fetchone()

        active = con.execute("""
            SELECT COUNT(*) FROM issued
            WHERE book_id=? AND status='Issued'
        """, (book_id,)).fetchone()[0]

        if book and active < book["quantity"] and due_date >= str(date.today()):

            con.execute("""
                INSERT INTO issued
                (book_id,student,issue_date,due_date)
                VALUES(?,?,?,?)
            """, (book_id, student, str(date.today()), due_date))

            con.commit()
            message = "Book issued successfully!"

        else:
            message = "Book unavailable or invalid due date!"

    available = con.execute("""
        SELECT * FROM books
        WHERE quantity > (
            SELECT COUNT(*) FROM issued
            WHERE issued.book_id=books.id
            AND status='Issued'
        )
    """).fetchall()

    con.close()

    return render_template_string(ISSUE_HTML,
        books=available, message=message)


ISSUE_HTML = """
<!DOCTYPE html>
<html>
<head><title>Issue Book</title>
""" + STYLE + """
</head>
<body>
<div class="nav">
    <b>📚 Library Manager</b>
    <a href="/dashboard">Dashboard</a>
</div>

<div class="container">
    <div class="card">
        <h1>Issue a Book</h1>
        <p class="msg">{{message}}</p>

        <form method="POST">
            <label>Select Book</label>
            <select name="book_id" required>
                {% for b in books %}
                <option value="{{b.id}}">
                    {{b.title}} - {{b.author}}
                </option>
                {% endfor %}
            </select>

            <label>Student Name</label>
            <input name="student" required>

            <label>Due Date</label>
            <input type="date" name="due_date"
                   min="{{today}}" required>

            <button>Issue Book</button>
        </form>
    </div>
</div>
</body>
</html>
""".replace('name="due_date"\n                   min="{{today}}"', 'name="due_date" min="{{today}}"')


# VIEW RECORDS AND RETURN BOOKS
@app.route("/records", methods=["GET", "POST"])
@login_required
def records():

    con = connect()

    if request.method == "POST":

        record_id = request.form["record_id"]

        con.execute("""
            UPDATE issued
            SET status='Returned'
            WHERE id=? AND status='Issued'
        """, (record_id,))

        con.commit()

    data = con.execute("""
        SELECT issued.*, books.title
        FROM issued
        JOIN books ON books.id=issued.book_id
        ORDER BY issued.id DESC
    """).fetchall()

    con.close()

    return render_template_string(RECORD_HTML,
        records=data, today=str(date.today()))


RECORD_HTML = """
<!DOCTYPE html>
<html>
<head><title>Issue Records</title>
""" + STYLE + """
</head>
<body>
<div class="nav">
    <b>📚 Library Manager</b>
    <a href="/dashboard">Dashboard</a>
</div>

<div class="container">
    <div class="card">
        <h1>Book Issue Records</h1>

        <table>
            <tr>
                <th>Book</th>
                <th>Student</th>
                <th>Issue Date</th>
                <th>Due Date</th>
                <th>Status</th>
                <th>Action</th>
            </tr>

            {% for r in records %}
            <tr>
                <td>{{r.title}}</td>
                <td>{{r.student}}</td>
                <td>{{r.issue_date}}</td>
                <td>{{r.due_date}}</td>

                <td>
                    {% if r.status == 'Returned' %}
                        <span style="color:green">Returned</span>
                    {% elif r.due_date < today %}
                        <span style="color:red">Overdue</span>
                    {% else %}
                        <span style="color:blue">Issued</span>
                    {% endif %}
                </td>

                <td>
                    {% if r.status == 'Issued' %}
                    <form method="POST">
                        <input type="hidden" name="record_id"
                               value="{{r.id}}">
                        <button class="green">Return</button>
                    </form>
                    {% else %}
                        Completed
                    {% endif %}
                </td>
            </tr>
            {% endfor %}
        </table>
    </div>
</div>
</body>
</html>
"""


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


if __name__ == "__main__":
    print("Library Book Due-Date Manager Started!")
    app.run(debug=True, host="127.0.0.1", port=5000)
