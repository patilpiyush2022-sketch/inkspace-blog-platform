# InkSpace — Blog Platform with Comments

A responsive full-stack blogging platform built with **Python Flask, MySQL/SQLite, HTML, CSS and Jinja**.

## Features
- Register and log in with securely hashed passwords.
- Create, read, edit and delete blog posts.
- Only the author can edit or delete their own posts.
- Authenticated users can comment on posts.
- REST API for listing, creating, reading, updating and deleting posts, plus creating comments.
- Responsive dark UI.
- SQLite default for quick local setup; MySQL supported through `DATABASE_URL`.

## 1. Requirements
- Python 3.10+
- pip
- MySQL Server (optional; SQLite is used by default)

## 2. Install and run (Windows PowerShell)
```powershell
cd blog_platform
py -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```
Open `.env`, replace `SECRET_KEY` with a long random value. The default SQLite database requires no extra setup.

Start the app:
```powershell
python app.py
```
Open **http://127.0.0.1:5000**.

## 3. Use MySQL instead of SQLite
Create a database and a dedicated user in MySQL:
```sql
CREATE DATABASE blog_platform CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'blog_user'@'localhost' IDENTIFIED BY 'choose_a_strong_password';
GRANT ALL PRIVILEGES ON blog_platform.* TO 'blog_user'@'localhost';
FLUSH PRIVILEGES;
```
Set this in `.env` (URL-encode special characters in the password):
```env
DATABASE_URL=mysql+pymysql://blog_user:choose_a_strong_password@localhost/blog_platform?charset=utf8mb4
```
Restart the app. Tables are created automatically on startup.

## 4. REST API
Authentication uses the same Flask session cookie as the website. Log in through the browser first when testing protected routes.

| Method | Endpoint | Description | Auth |
|---|---|---|---|
| GET | `/api/posts` | List all posts | No |
| GET | `/api/posts/<id>` | Get a post and its comments | No |
| POST | `/api/posts` | Create a post (`title`, `body`) | Yes |
| PUT | `/api/posts/<id>` | Update own post | Yes, owner |
| DELETE | `/api/posts/<id>` | Delete own post | Yes, owner |
| POST | `/api/posts/<id>/comments` | Add comment (`body`) | Yes |

Example JSON:
```json
{"title":"My first post","body":"Hello, InkSpace!"}
```
Use `Content-Type: application/json`. Protected API endpoints require an authenticated session.

## 5. Project structure
```text
blog_platform/
├── app.py
├── requirements.txt
├── .env.example
├── README.md
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── post.html
│   ├── post_form.html
│   └── error.html
└── static/
    └── style.css
```

## Security and production notes
Passwords are hashed using Werkzeug. Post ownership is checked on edit/delete. Before public deployment, set a strong secret key, turn `FLASK_DEBUG=0`, use HTTPS, add CSRF protection/rate limiting, and configure secure session cookies. For a larger production app, use Flask-Migrate for schema migrations rather than relying on `create_all()`.
