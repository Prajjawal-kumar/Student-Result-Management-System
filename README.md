# 🎓 Student Result Management System

A full-stack web application built with **Flask + SQLAlchemy + SQLite** featuring role-based authentication for Admin and Student users.

---

## Features

**Admin**
- Add, view, and delete students with login credentials
- Manage subjects (add/delete)
- Enter and update marks for any student/subject/exam type
- View any student's full result card with grades

**Student**
- Secure login with personal credentials
- View own results — subject-wise marks, percentage, grade
- Overall performance summary with pass/fail status

---

## Tech Stack
- **Backend:** Python, Flask, Flask-SQLAlchemy
- **Database:** SQLite (easily swappable to MySQL)
- **Auth:** Werkzeug password hashing, Flask sessions
- **Frontend:** Jinja2 templates, vanilla CSS

---

## How to Run

```bash
# 1. Clone the repo
git clone https://github.com/yourusername/student-rms.git
cd student-rms

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
python app.py

# 4. Open in browser
http://127.0.0.1:5000
```

**Default Admin Login:**
- Username: `admin`
- Password: `admin123`

---

## Grade Scale
| Grade | Percentage |
|-------|-----------|
| O     | 90–100%   |
| A+    | 80–89%    |
| A     | 70–79%    |
| B+    | 60–69%    |
| B     | 50–59%    |
| C     | 40–49%    |
| F     | Below 40% |

---

## Author
**Prajjawal Kumar** — B.Tech CSE, IEC College of Engineering & Technology
