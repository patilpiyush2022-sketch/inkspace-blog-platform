import os
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-development-secret")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL", "sqlite:///blog_platform.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    posts = db.relationship("Post", backref="author", lazy=True, cascade="all, delete-orphan")
    comments = db.relationship("Comment", backref="author", lazy=True, cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    comments = db.relationship("Comment", backref="post", lazy=True, cascade="all, delete-orphan")

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    body = db.Column(db.String(1000), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey("post.id"), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def owns_post(post):
    if post.user_id != current_user.id:
        abort(403)

@app.route("/")
def index():
    posts = Post.query.order_by(Post.created_at.desc()).all()
    return render_template("index.html", posts=posts)

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(username) < 3 or len(username) > 40:
            flash("Username must be between 3 and 40 characters.", "error")
        elif "@" not in email or len(email) > 120:
            flash("Enter a valid email address.", "error")
        elif len(password) < 8:
            flash("Password must contain at least 8 characters.", "error")
        elif User.query.filter((User.username == username) | (User.email == email)).first():
            flash("Username or email is already registered.", "error")
        else:
            user = User(username=username, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Welcome! Your account has been created.", "success")
            return redirect(url_for("index"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))
    if request.method == "POST":
        identity = request.form.get("identity", "").strip()
        user = User.query.filter((User.email == identity.lower()) | (User.username == identity)).first()
        if user and user.check_password(request.form.get("password", "")):
            login_user(user)
            return redirect(request.args.get("next") or url_for("index"))
        flash("Invalid username/email or password.", "error")
    return render_template("login.html")

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))

@app.route("/post/new", methods=["GET", "POST"])
@login_required
def new_post():
    if request.method == "POST":
        title, body = request.form.get("title", "").strip(), request.form.get("body", "").strip()
        if not title or not body:
            flash("Both title and content are required.", "error")
        elif len(title) > 180:
            flash("Title must be 180 characters or fewer.", "error")
        else:
            post = Post(title=title, body=body, author=current_user)
            db.session.add(post)
            db.session.commit()
            flash("Your post has been published.", "success")
            return redirect(url_for("view_post", post_id=post.id))
    return render_template("post_form.html", post=None)

@app.route("/post/<int:post_id>")
def view_post(post_id):
    post = db.get_or_404(Post, post_id)
    return render_template("post.html", post=post)

@app.route("/post/<int:post_id>/edit", methods=["GET", "POST"])
@login_required
def edit_post(post_id):
    post = db.get_or_404(Post, post_id)
    owns_post(post)
    if request.method == "POST":
        title, body = request.form.get("title", "").strip(), request.form.get("body", "").strip()
        if not title or not body:
            flash("Both title and content are required.", "error")
        elif len(title) > 180:
            flash("Title must be 180 characters or fewer.", "error")
        else:
            post.title, post.body = title, body
            db.session.commit()
            flash("Post updated.", "success")
            return redirect(url_for("view_post", post_id=post.id))
    return render_template("post_form.html", post=post)

@app.route("/post/<int:post_id>/delete", methods=["POST"])
@login_required
def delete_post(post_id):
    post = db.get_or_404(Post, post_id)
    owns_post(post)
    db.session.delete(post)
    db.session.commit()
    flash("Post deleted.", "success")
    return redirect(url_for("index"))

@app.route("/post/<int:post_id>/comment", methods=["POST"])
@login_required
def add_comment(post_id):
    post = db.get_or_404(Post, post_id)
    body = request.form.get("body", "").strip()
    if not body or len(body) > 1000:
        flash("Comment must be between 1 and 1000 characters.", "error")
    else:
        db.session.add(Comment(body=body, author=current_user, post=post))
        db.session.commit()
    return redirect(url_for("view_post", post_id=post.id) + "#comments")

# REST API: JSON endpoints for posts and comments.
def post_json(post):
    return {"id": post.id, "title": post.title, "body": post.body,
            "author": post.author.username, "user_id": post.user_id,
            "created_at": post.created_at.isoformat(), "comments_count": len(post.comments)}

@app.get("/api/posts")
def api_posts():
    return jsonify([post_json(p) for p in Post.query.order_by(Post.created_at.desc()).all()])

@app.get("/api/posts/<int:post_id>")
def api_get_post(post_id):
    p = db.get_or_404(Post, post_id)
    data = post_json(p)
    data["comments"] = [{"id": c.id, "body": c.body, "author": c.author.username,
                         "created_at": c.created_at.isoformat()} for c in p.comments]
    return jsonify(data)

@app.post("/api/posts")
@login_required
def api_create_post():
    data = request.get_json(silent=True) or {}
    title, body = str(data.get("title", "")).strip(), str(data.get("body", "")).strip()
    if not title or not body or len(title) > 180:
        return jsonify(error="A title (max 180 characters) and body are required."), 400
    p = Post(title=title, body=body, author=current_user)
    db.session.add(p); db.session.commit()
    return jsonify(post_json(p)), 201

@app.put("/api/posts/<int:post_id>")
@login_required
def api_update_post(post_id):
    p = db.get_or_404(Post, post_id)
    if p.user_id != current_user.id:
        return jsonify(error="You can only edit your own posts."), 403
    data = request.get_json(silent=True) or {}
    title, body = str(data.get("title", p.title)).strip(), str(data.get("body", p.body)).strip()
    if not title or not body or len(title) > 180:
        return jsonify(error="A title (max 180 characters) and body are required."), 400
    p.title, p.body = title, body
    db.session.commit()
    return jsonify(post_json(p))

@app.delete("/api/posts/<int:post_id>")
@login_required
def api_delete_post(post_id):
    p = db.get_or_404(Post, post_id)
    if p.user_id != current_user.id:
        return jsonify(error="You can only delete your own posts."), 403
    db.session.delete(p); db.session.commit()
    return jsonify(message="Post deleted.")

@app.post("/api/posts/<int:post_id>/comments")
@login_required
def api_add_comment(post_id):
    p = db.get_or_404(Post, post_id)
    data = request.get_json(silent=True) or {}
    body = str(data.get("body", "")).strip()
    if not body or len(body) > 1000:
        return jsonify(error="Comment must be between 1 and 1000 characters."), 400
    c = Comment(body=body, author=current_user, post=p)
    db.session.add(c); db.session.commit()
    return jsonify(id=c.id, body=c.body, author=current_user.username), 201

@app.errorhandler(403)
def forbidden(_):
    if request.path.startswith("/api/"):
        return jsonify(error="Forbidden"), 403
    return render_template("error.html", code=403, message="You don't have permission to do that."), 403

@app.errorhandler(404)
def not_found(_):
    if request.path.startswith("/api/"):
        return jsonify(error="Not found"), 404
    return render_template("error.html", code=404, message="The page you requested doesn't exist."), 404

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1")
