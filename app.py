import os
import sqlite3
import datetime
from flask import Flask, request, redirect, url_for, session
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "change_this_in_production"

DB_PATH = "site.db"
UPLOAD_FOLDER = "static/uploads"
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

CATEGORIES = ["Technology", "Science", "Art", "Cybercrime", "Crime"]
ADMIN_EMAIL = "kkxc@fbi.ac"
ADMIN_PASSWORD = "kkxc.1234.1234"

# ---------------- Database Helpers ----------------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_admin INTEGER NOT NULL DEFAULT 0
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS articles(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            category TEXT NOT NULL,
            created_at TEXT NOT NULL,
            cover_url TEXT,
            author TEXT NOT NULL
        )
    """)
    cur.execute("SELECT id FROM users WHERE email = ?", (ADMIN_EMAIL,))
    if not cur.fetchone():
        cur.execute("INSERT INTO users (email, password, is_admin) VALUES (?, ?, 1)",
                    (ADMIN_EMAIL, ADMIN_PASSWORD))
    conn.commit()
    conn.close()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def logged_in():
    return session.get("user_email") is not None

def admin_user():
    return session.get("is_admin") is True

# ---------------- Layout ----------------
def layout(title, body_html):
    return f"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
<!-- TinyMCE -->
<script src="https://cdn.tiny.cloud/1/qz7kp2ousn5k29gaqj5n3373bigduv8aqvc65it6u4dj5s7o/tinymce/8/tinymce.min.js" referrerpolicy="origin" crossorigin="anonymous"></script>
<script>
tinymce.init({{
    selector: 'textarea',
    plugins: [
      'anchor autolink charmap codesample emoticons link lists media searchreplace table visualblocks wordcount',
      'checklist mediaembed casechange formatpainter pageembed a11ychecker tinymcespellchecker permanentpen powerpaste advtable advcode advtemplate ai uploadcare mentions tinycomments tableofcontents footnotes mergetags autocorrect typography inlinecss markdown importword exportword exportpdf'
    ],
    toolbar: 'undo redo | blocks fontfamily fontsize | bold italic underline strikethrough | link media table mergetags | addcomment showcomments | spellcheckdialog a11ycheck typography uploadcare | align lineheight | checklist numlist bullist indent outdent | emoticons charmap | removeformat',
    tinycomments_mode: 'embedded',
    tinycomments_author: 'Author name',
    mergetags_list: [
      {{ value: 'First.Name', title: 'First Name' }},
      {{ value: 'Email', title: 'Email' }},
    ],
    ai_request: (request, respondWith) => respondWith.string(() => Promise.reject('See docs to implement AI Assistant')),
    uploadcare_public_key: '24b0a96fd230ae54e160'
}});
</script>
<style>
:root {{
    --primary:#333;
    --bg:#f8f8f8;
    --card-bg:#fff;
    --text:#222;
    --secondary:#666;
    --hover:#555;
}}
body {{
    background: var(--bg);
    color: var(--text);
    font-family:'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
    padding-top:70px;
}}
.navbar {{
    background:#fff !important;
    box-shadow:0 2px 10px rgba(0,0,0,.1);
    transition:0.3s;
}}
.nav-link {{
    color: var(--text) !important;
    transition:0.3s;
}}
.nav-link:hover {{ color: var(--primary) !important; transform: scale(1.05); }}
.hero {{
    background: linear-gradient(135deg, #e0e0e0 0%, #ffffff 100%);
    border-radius:16px;
    padding:6rem 2rem;
    text-align:center;
    margin-bottom:3rem;
    box-shadow:0 4px 16px rgba(0,0,0,.1);
}}
.hero h1 {{ font-size:3.2rem; font-weight:bold; }}
.hero p {{ font-size:1.4rem; color:#555; }}
.card-article {{
    background: var(--card-bg); border-radius:16px;
    transition:.3s;
    box-shadow:0 2px 8px rgba(0,0,0,.05);
}}
.card-article:hover {{
    transform: translateY(-3px);
    box-shadow:0 6px 20px rgba(0,0,0,.1);
}}
.badge-category {{ background:#333; color:#fff; }}
.card-img-top {{ max-height:200px; object-fit:cover; border-radius:12px; }}
footer {{ margin-top:3rem; padding:1rem 0; text-align:center; color:var(--secondary); }}
input, textarea, select {{ background:#f0f0f0; color:#222; border:1px solid #ccc; }}
button {{ transition:.3s; }}
button:hover {{ opacity:.85; }}
</style>
</head>
<body>
<nav class="navbar navbar-expand-lg fixed-top">
<div class="container">
<a class="navbar-brand" href="/">Project 07</a>
<div class="collapse navbar-collapse">
<ul class="navbar-nav me-auto">
<li class="nav-item"><a class="nav-link" href="/">All</a></li>
{''.join(f'<li class="nav-item"><a class="nav-link" href="/?category={c}">{c}</a></li>' for c in CATEGORIES)}
</ul>
<div class="d-flex">
{"<span class='me-2'>{}</span><a href='/admin' class='btn btn-outline-dark me-2'>Admin</a><a href='/logout' class='btn btn-dark'>Logout</a>".format(session.get('user_email')) if logged_in() else "<a href='/login' class='btn btn-outline-dark me-2'>Login</a><a href='/register' class='btn btn-dark'>Create Account</a>"}
</div>
</div>
</div>
</nav>
<div class="container">
{body_html}
</div>
<footer>© {datetime.datetime.now().year} Project 07 | Flask + SQLite + Bootstrap</footer>
<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
"""

# ---------------- Homepage ----------------
@app.route("/")
def home():
    category = request.args.get("category")
    search = request.args.get("search")
    conn = get_db()
    cur = conn.cursor()
    if category:
        cur.execute("SELECT * FROM articles WHERE category=? ORDER BY id DESC", (category,))
    elif search:
        cur.execute("SELECT * FROM articles WHERE title LIKE ? ORDER BY id DESC", (f"%{search}%",))
    else:
        cur.execute("SELECT * FROM articles ORDER BY id DESC")
    articles = cur.fetchall()
    conn.close()

    hero_html = f"""
    <div class="hero mb-4">
        <h1>Project 07</h1>
        <p>Explore tech, cybercrime, and digital culture with style.</p>
        <form method="get" class="d-flex justify-content-center mt-3">
            <input type="text" name="search" class="form-control w-50" placeholder="Search articles...">
            <button class="btn btn-dark ms-2">Search</button>
        </form>
    </div>
    """

    body = hero_html + "<div class='row g-4'>"
    for a in articles:
        body += "<div class='col-md-6'><div class='card card-article'>"
        if a["cover_url"]:
            body += f'<img src="{a["cover_url"]}" class="card-img-top">'
        body += "<div class='card-body'>"
        body += f"<h5><a href='/article/{a['id']}'>{a['title']}</a></h5>"
        body += f"<small class='text-muted'>By {a['author']} | {a['created_at']}</small><br>"
        body += f"<span class='badge badge-category'>{a['category']}</span>"
        snippet = a['content'][:150] + ('...' if len(a['content']) > 150 else '')
        body += f"<p>{snippet}</p>"
        body += "</div></div></div>"
    if not articles:
        body += "<p>No articles found.</p>"
    body += "</div>"
    return layout("Project 07 — Articles", body)

# ---------------- Single Article Page ----------------
@app.route("/article/<int:article_id>")
def article_page(article_id):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM articles WHERE id=?", (article_id,))
    a = cur.fetchone()
    conn.close()
    if not a:
        return layout("Article Not Found", "<p>Article not found.</p>")
    body = "<div class='card card-article'>"
    if a["cover_url"]:
        body += f'<img src="{a["cover_url"]}" class="card-img-top mb-3">'
    body += "<div class='card-body'>"
    body += f"<h2>{a['title']}</h2>"
    body += f"<small class='text-muted'>By {a['author']} | {a['created_at']}</small><br>"
    body += f"<span class='badge badge-category'>{a['category']}</span>"
    body += f"<p class='mt-3'>{a['content']}</p>"
    body += "</div></div>"
    return layout(a['title'], body)

# ---------------- Login / Register / Logout ----------------
@app.route("/login", methods=["GET","POST"])
def login():
    error=""
    if request.method=="POST":
        email = request.form.get("email")
        password = request.form.get("password")
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email=? AND password=?", (email, password))
        user = cur.fetchone()
        conn.close()
        if user:
            session["user_email"] = user["email"]
            session["is_admin"] = bool(user["is_admin"])
            return redirect(url_for("home"))
        else:
            error="Invalid email or password."
    body = f"""
    <div class='col-md-6 offset-md-3'>
        <h2>Login</h2>
        <form method='post'>
        <label>Email</label>
        <input type='email' name='email' class='form-control' required>
        <label>Password</label>
        <input type='password' name='password' class='form-control' required>
        <button class='btn btn-dark mt-2'>Login</button>
        </form>
        <p style='color:red'>{error}</p>
    </div>
    """
    return layout("Login", body)

@app.route("/register", methods=["GET","POST"])
def register():
    error=""
    if request.method=="POST":
        email = request.form.get("email")
        password = request.form.get("password")
        conn = get_db()
        cur = conn.cursor()
        try:
            cur.execute("INSERT INTO users (email,password) VALUES (?,?)", (email,password))
            conn.commit()
            conn.close()
            return redirect(url_for("login"))
        except:
            conn.close()
            error="Email already exists."
    body = f"""
    <div class='col-md-6 offset-md-3'>
        <h2>Create Account</h2>
        <form method='post'>
        <label>Email</label>
        <input type='email' name='email' class='form-control' required>
        <label>Password</label>
        <input type='password' name='password' class='form-control' required>
        <button class='btn btn-dark mt-2'>Create Account</button>
        </form>
        <p style='color:red'>{error}</p>
    </div>
    """
    return layout("Create Account", body)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

# ---------------- Admin Panel ----------------
@app.route("/admin", methods=["GET"])
def admin():
    if not logged_in() or not admin_user():
        return redirect(url_for("login"))
    conn = get_db()
    cur = conn.cursor()
    articles = cur.execute("SELECT * FROM articles ORDER BY id DESC").fetchall()
    users = cur.execute("SELECT * FROM users").fetchall()
    conn.close()

    body = """
    <h2>Admin Panel</h2>
    <ul class="nav nav-tabs mb-3" id="adminTabs" role="tablist">
      <li class="nav-item" role="presentation">
        <button class="nav-link active" id="articles-tab" data-bs-toggle="tab" data-bs-target="#articles" type="button" role="tab">Articles</button>
      </li>
      <li class="nav-item" role="presentation">
        <button class="nav-link" id="users-tab" data-bs-toggle="tab" data-bs-target="#users" type="button" role="tab">Users</button>
      </li>
    </ul>
    <div class="tab-content" id="adminTabsContent">
      <div class="tab-pane fade show active" id="articles" role="tabpanel">
        <h4>Add Article</h4>
        <form method='post' action='/add_article' enctype='multipart/form-data'>
          <label>Title</label><input name='title' class='form-control' required>
          <label>Category</label><select name='category' class='form-control'>
          """ + "".join(f"<option value='{c}'>{c}</option>" for c in CATEGORIES) + """
          </select>
          <label>Content</label><textarea name='content' class='form-control' rows='10'></textarea>
          <label>Cover Image</label><input type='file' name='cover' class='form-control'>
          <button class='btn btn-dark mt-2'>Publish</button>
        </form>
        <h4 class='mt-4'>Existing Articles</h4>
    """
    for a in articles:
        body += f"""
        <div class='card card-article mb-2'>
            <div class='card-body'>
            <h5>{a['title']}</h5>
            <small>{a['created_at']} | {a['category']} | {a['author']}</small>
            <form method='post' action='/delete_article' style='margin-top:5px'>
            <input type='hidden' name='id' value='{a['id']}'>
            <button class='btn btn-danger btn-sm'>Delete</button>
            </form>
            </div>
        </div>
        """
    body += "</div>"  # End articles tab

    body += "<div class='tab-pane fade' id='users' role='tabpanel'><h4>Users</h4>"
    for u in users:
        body += f"<div class='card card-article mb-2'><div class='card-body'>{u['email']} | Admin: {bool(u['is_admin'])}</div></div>"
    body += "</div></div>"  # End users tab & tab-content

    return layout("Admin Panel", body)

@app.route("/add_article", methods=["POST"])
def add_article():
    if not logged_in() or not admin_user():
        return redirect(url_for("login"))
    title = request.form.get("title")
    category = request.form.get("category")
    content = request.form.get("content")
    cover_url = None
    file = request.files.get("cover")
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(path)
        cover_url = "/" + path.replace("\\", "/")
    conn = get_db()
    cur = conn.cursor()
    cur.execute("INSERT INTO articles (title, content, category, created_at, cover_url, author) VALUES (?, ?, ?, ?, ?, ?)",
                (title, content, category, datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), cover_url, session["user_email"]))
    conn.commit()
    conn.close()
    return redirect(url_for("admin"))

@app.route("/delete_article", methods=["POST"])
def delete_article():
    if not logged_in() or not admin_user():
        return redirect(url_for("login"))
    article_id = request.form.get("id")
    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM articles WHERE id=?", (article_id,))
    conn.commit()
    conn.close()
    return redirect(url_for("admin"))

# ---------------- Run App ----------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=8080)
