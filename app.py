from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import os

app = Flask(__name__)
app.secret_key = "srms_secret_key_2026"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///student_rms.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ─────────────────────────────────────────────
# MODELS
# ─────────────────────────────────────────────

class User(db.Model):
    id       = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role     = db.Column(db.String(10), nullable=False)  # 'admin' or 'student'

class Student(db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    roll_no    = db.Column(db.String(20), unique=True, nullable=False)
    name       = db.Column(db.String(100), nullable=False)
    branch     = db.Column(db.String(50), nullable=False)
    semester   = db.Column(db.Integer, nullable=False)
    user_id    = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    results    = db.relationship('Result', backref='student', lazy=True, cascade='all, delete-orphan')

class Subject(db.Model):
    id   = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)

class Result(db.Model):
    id         = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey('subject.id'), nullable=False)
    marks      = db.Column(db.Float, nullable=False)
    max_marks  = db.Column(db.Float, nullable=False, default=100)
    exam_type  = db.Column(db.String(30), nullable=False)  # Midterm / Final
    subject    = db.relationship('Subject', backref='results')

# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def grade(marks, max_marks):
    pct = (marks / max_marks) * 100
    if pct >= 90: return 'O'
    if pct >= 80: return 'A+'
    if pct >= 70: return 'A'
    if pct >= 60: return 'B+'
    if pct >= 50: return 'B'
    if pct >= 40: return 'C'
    return 'F'

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login first.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated

# ─────────────────────────────────────────────
# AUTH ROUTES
# ─────────────────────────────────────────────

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role']     = user.role
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(url_for('dashboard'))
        flash('Invalid username or password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))

# ─────────────────────────────────────────────
# DASHBOARD
# ─────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    if session['role'] == 'admin':
        total_students = Student.query.count()
        total_subjects = Subject.query.count()
        total_results  = Result.query.count()
        students       = Student.query.order_by(Student.name).all()
        return render_template('admin_dashboard.html',
                               total_students=total_students,
                               total_subjects=total_subjects,
                               total_results=total_results,
                               students=students)
    else:
        student = Student.query.filter_by(user_id=session['user_id']).first()
        results = []
        if student:
            for r in student.results:
                results.append({
                    'subject': r.subject.name,
                    'code':    r.subject.code,
                    'marks':   r.marks,
                    'max':     r.max_marks,
                    'pct':     round((r.marks/r.max_marks)*100, 1),
                    'grade':   grade(r.marks, r.max_marks),
                    'exam':    r.exam_type
                })
            total_marks  = sum(r['marks'] for r in results)
            total_max    = sum(r['max']   for r in results)
            overall_pct  = round((total_marks/total_max)*100, 1) if total_max else 0
            overall_grade = grade(total_marks, total_max) if total_max else 'N/A'
        else:
            overall_pct = 0
            overall_grade = 'N/A'
        return render_template('student_dashboard.html',
                               student=student,
                               results=results,
                               overall_pct=overall_pct,
                               overall_grade=overall_grade)

# ─────────────────────────────────────────────
# ADMIN — STUDENTS
# ─────────────────────────────────────────────

@app.route('/admin/students/add', methods=['GET','POST'])
@login_required
@admin_required
def add_student():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        name     = request.form['name'].strip()
        roll_no  = request.form['roll_no'].strip()
        branch   = request.form['branch'].strip()
        semester = int(request.form['semester'])

        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'danger')
            return redirect(url_for('add_student'))

        user = User(username=username,
                    password=generate_password_hash(password),
                    role='student')
        db.session.add(user)
        db.session.flush()

        student = Student(roll_no=roll_no, name=name, branch=branch,
                          semester=semester, user_id=user.id)
        db.session.add(student)
        db.session.commit()
        flash(f'Student {name} added successfully!', 'success')
        return redirect(url_for('dashboard'))

    return render_template('add_student.html')

@app.route('/admin/students/delete/<int:student_id>')
@login_required
@admin_required
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    user    = User.query.get(student.user_id)
    db.session.delete(student)
    if user:
        db.session.delete(user)
    db.session.commit()
    flash('Student deleted.', 'info')
    return redirect(url_for('dashboard'))

# ─────────────────────────────────────────────
# ADMIN — SUBJECTS
# ─────────────────────────────────────────────

@app.route('/admin/subjects', methods=['GET','POST'])
@login_required
@admin_required
def subjects():
    if request.method == 'POST':
        name = request.form['name'].strip()
        code = request.form['code'].strip().upper()
        if Subject.query.filter_by(code=code).first():
            flash('Subject code already exists.', 'danger')
        else:
            db.session.add(Subject(name=name, code=code))
            db.session.commit()
            flash(f'Subject {name} added!', 'success')
    all_subjects = Subject.query.order_by(Subject.name).all()
    return render_template('subjects.html', subjects=all_subjects)

@app.route('/admin/subjects/delete/<int:subject_id>')
@login_required
@admin_required
def delete_subject(subject_id):
    subject = Subject.query.get_or_404(subject_id)
    db.session.delete(subject)
    db.session.commit()
    flash('Subject deleted.', 'info')
    return redirect(url_for('subjects'))

# ─────────────────────────────────────────────
# ADMIN — RESULTS
# ─────────────────────────────────────────────

@app.route('/admin/results/add', methods=['GET','POST'])
@login_required
@admin_required
def add_result():
    students = Student.query.order_by(Student.name).all()
    subjects = Subject.query.order_by(Subject.name).all()
    if request.method == 'POST':
        student_id = int(request.form['student_id'])
        subject_id = int(request.form['subject_id'])
        marks      = float(request.form['marks'])
        max_marks  = float(request.form['max_marks'])
        exam_type  = request.form['exam_type']

        if marks > max_marks:
            flash('Marks cannot exceed maximum marks.', 'danger')
            return render_template('add_result.html', students=students, subjects=subjects)

        existing = Result.query.filter_by(
            student_id=student_id, subject_id=subject_id, exam_type=exam_type).first()
        if existing:
            existing.marks     = marks
            existing.max_marks = max_marks
            flash('Result updated successfully!', 'success')
        else:
            db.session.add(Result(student_id=student_id, subject_id=subject_id,
                                  marks=marks, max_marks=max_marks, exam_type=exam_type))
            flash('Result added successfully!', 'success')
        db.session.commit()
        return redirect(url_for('dashboard'))

    return render_template('add_result.html', students=students, subjects=subjects)

@app.route('/admin/results/<int:student_id>')
@login_required
@admin_required
def view_student_result(student_id):
    student = Student.query.get_or_404(student_id)
    results = []
    for r in student.results:
        results.append({
            'subject': r.subject.name,
            'code':    r.subject.code,
            'marks':   r.marks,
            'max':     r.max_marks,
            'pct':     round((r.marks/r.max_marks)*100, 1),
            'grade':   grade(r.marks, r.max_marks),
            'exam':    r.exam_type
        })
    total_marks = sum(r['marks'] for r in results)
    total_max   = sum(r['max']   for r in results)
    overall_pct = round((total_marks/total_max)*100, 1) if total_max else 0
    overall_grade = grade(total_marks, total_max) if total_max else 'N/A'
    return render_template('view_result.html', student=student, results=results,
                           overall_pct=overall_pct, overall_grade=overall_grade)

# ─────────────────────────────────────────────
# INIT DB + SEED ADMIN
# ─────────────────────────────────────────────

def init_db():
    db.create_all()
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin',
                     password=generate_password_hash('admin123'),
                     role='admin')
        db.session.add(admin)
        db.session.commit()
        print("✅ Admin created — username: admin | password: admin123")

if __name__ == '__main__':
    with app.app_context():
        init_db()
    app.run(debug=True)
