
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash
)
from functools import wraps
from pathlib import Path
import csv
import sqlite3
import os

from database import (
    initialize_database,
    save_student,
    save_career_goal,
    add_skill_progress,
    get_skill_progress,
    add_milestone,
    get_milestones,
    update_milestone,
    update_skill_status,
    create_user,
    verify_user,
    get_user_by_email,
    get_student_by_account,
    get_career_goal,
    get_connection
)

from recommendation_engine import recommend_careers
from resume_analyzer import analyze_resume
from resource_recommender import recommend_resources


app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "pathpilot-development-key-change-before-deployment"
)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

initialize_database()

BASE_DIR = Path(__file__).resolve().parent
CAREER_FILE = BASE_DIR / "data" / "careers.csv"


# -------------------------------
# LOGIN PROTECTION
# -------------------------------


@app.route("/login", methods=["GET", "POST"])
def login():

    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        user = verify_user(email, password)

        if user:
            session.clear()
            session["user_id"] = user["id"]

            student = get_student_by_account(user["id"])

            if student:
                goal = get_career_goal(student["id"])

                if goal:
                    return redirect(
                        url_for(
                            "dashboard",
                            student_id=student["id"]
                        )
                    )

            return redirect(url_for("home"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")

def login_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("login"))

        return route_function(*args, **kwargs)

    return wrapper


def owns_student(student_id):
    with get_connection() as connection:
        student = connection.execute(
            """
            SELECT id FROM students
            WHERE id = ? AND account_id = ?
            """,
            (student_id, session["user_id"])
        ).fetchone()

    return student is not None


# -------------------------------
# CAREER DATA
# -------------------------------

def load_careers():
    careers = []

    with CAREER_FILE.open(
        "r", newline="", encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        for row in reader:
            row["skills"] = [
                skill.strip().lower()
                for skill in row["skills"].split("|")
            ]

            row["interests"] = [
                item.strip().lower()
                for item in row["interests"].split("|")
            ]

            careers.append(row)

    return careers


# -------------------------------
# REGISTRATION
# -------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.", "error")

        elif len(password) < 8:
            flash(
                "Password must contain at least 8 characters.",
                "error"
            )

        elif get_user_by_email(email):
            flash("An account with this email already exists.", "error")

        else:
            try:
                user_id = create_user(name, email, password)

                session.clear()
                session["user_id"] = user_id

                flash("Account created successfully!", "success")
                return redirect(url_for("home"))

            except sqlite3.IntegrityError:
                flash("This email is already registered.", "error")

    return render_template("register.html")


# -------------------------------
# LOGIN
# -------------------------------


# -------------------------------
# LOGOUT
# -------------------------------

@app.route("/logout")
@login_required
def logout():

    session.clear()
    flash("You have been logged out.", "success")

    return redirect(url_for("login"))


# -------------------------------
# HOME AND CAREER RECOMMENDATIONS
# -------------------------------

@app.route("/", methods=["GET", "POST"])
@login_required
def home():

    student_id = None
    recommendations = []
    submitted = False

    if request.method == "POST":

        submitted = True

        name = request.form.get("name", "").strip()
        raw_skills = request.form.get("skills", "")
        raw_interests = request.form.get("interests", "")

        student_skills = {
            item.strip().lower()
            for item in raw_skills.split(",")
            if item.strip()
        }

        student_interests = {
            item.strip().lower()
            for item in raw_interests.split(",")
            if item.strip()
        }

        if name and student_skills and student_interests:

            recommendations = recommend_careers(
                student_skills,
                student_interests
            )

            print("RECOMMENDATIONS COUNT:", len(recommendations))

            student_id = save_student(
                name,
                student_skills,
                student_interests,
                account_id=session["user_id"]
            )

            for career in recommendations:
                career["resources"] = recommend_resources(
                    set(career["missing"])
                )

        else:
            flash(
                "Please enter your name, skills, and interests.",
                "error"
            )

    return render_template(
        "index.html",
        recommendations=recommendations,
        submitted=submitted,
        student_id=student_id
    )


# -------------------------------
# CHOOSE CAREER
# -------------------------------

@app.route("/choose-career", methods=["POST"])
@login_required
def choose_career():

    student_id = request.form.get("student_id", type=int)
    career_name = request.form.get("career_name", "").strip()

    matched_skills = request.form.getlist("matched_skills")
    missing_skills = request.form.getlist("missing_skills")

    if (
        not student_id
        or not career_name
        or not owns_student(student_id)
    ):
        return "Unauthorized access", 403

    save_career_goal(student_id, career_name)

    for skill in matched_skills:
        add_skill_progress(student_id, skill)
        update_skill_status(student_id, skill, "Completed")

    for skill in missing_skills:
        add_skill_progress(student_id, skill)

    career_roadmaps = {
        "Data Scientist": [
            "Python for Data Science",
            "Statistics and Probability",
            "NumPy and Pandas",
            "Data Visualization",
            "Machine Learning",
            "Build Data Science Projects"
        ],

        "AI/ML Engineer": [
            "Python Programming",
            "Mathematics for Machine Learning",
            "NumPy and Pandas",
            "Machine Learning Algorithms",
            "Deep Learning",
            "Build and Deploy AI Projects"
        ],

        "Data Analyst": [
            "Excel and Data Fundamentals",
            "SQL",
            "Python for Data Analysis",
            "Statistics",
            "Power BI or Tableau",
            "Build Analytics Projects"
        ],

        "Software Developer": [
            "Programming Fundamentals",
            "Data Structures and Algorithms",
            "Object-Oriented Programming",
            "Database Management",
            "Web Development",
            "Build Software Projects"
        ],

        "Cybersecurity Analyst": [
            "Networking Fundamentals",
            "Linux Fundamentals",
            "Python for Cybersecurity",
            "Operating System Security",
            "Security Tools and Concepts",
            "Build Cybersecurity Labs"
        ]
    }

    milestone_titles = career_roadmaps.get(
        career_name,
        [
            "Programming Fundamentals",
            "Core Technical Skills",
            "Build Projects",
            "Advanced Learning",
            "Final Portfolio Project"
        ]
    )

    for title in milestone_titles:
        add_milestone(student_id, title)

    return redirect(
        url_for("dashboard", student_id=student_id)
    )


# -------------------------------
# STUDENT DASHBOARD
# -------------------------------

@app.route("/dashboard/<int:student_id>")
@login_required
def dashboard(student_id):

    if not owns_student(student_id):
        return "Unauthorized access", 403

    milestones = [
        dict(milestone)
        for milestone in get_milestones(student_id)
    ]

    milestone_skill_map = {
        "Python for Data Science": {"python"},
        "Python Programming": {"python"},
        "Statistics and Probability": {"statistics", "mathematics"},
        "Mathematics for Machine Learning": {"mathematics", "statistics"},
        "NumPy and Pandas": {"python"},
        "Data Visualization": {"data visualization"},
        "Machine Learning": {"machine learning"},
        "Machine Learning Algorithms": {"machine learning", "algorithms"},
        "Deep Learning": {"deep learning"},
        "Build and Deploy AI Projects": {"model deployment", "python"},
        "SQL": {"sql"},
        "Networking Fundamentals": {"networking"},
        "Linux Fundamentals": {"linux"},
        "Python for Cybersecurity": {"python", "security fundamentals"},
        "Security Tools and Concepts": {"security fundamentals"},
        "Excel and Data Fundamentals": {"excel"},
        "Problem Solving": {"problem solving"},
    }

    for milestone in milestones:

        skills = milestone_skill_map.get(
            milestone["title"],
            {milestone["title"].lower()}
        )

        milestone["resources"] = recommend_resources(skills)

    with get_connection() as connection:

        student = connection.execute(
            "SELECT * FROM students WHERE id = ?",
            (student_id,)
        ).fetchone()

        goal = connection.execute(
            """
            SELECT career_name FROM career_goals
            WHERE student_id = ?
            """,
            (student_id,)
        ).fetchone()

    if not student or not goal:
        return "Student or career goal not found", 404

    skills = get_skill_progress(student_id)

    total_skills = len(skills)

    completed_skills = sum(
        1 for skill in skills
        if skill["status"] == "Completed"
    )

    progress = (
        round(completed_skills / total_skills * 100)
        if total_skills else 0
    )

    return render_template(
        "dashboard.html",
        milestones=milestones,
        student=student,
        goal=goal,
        skills=skills,
        progress=progress
    )


# -------------------------------
# UPDATE SKILL
# -------------------------------

@app.route("/update-skill", methods=["POST"])
@login_required
def update_skill():

    student_id = request.form.get("student_id", type=int)
    skill = request.form.get("skill", "").strip()
    status = request.form.get("status", "")

    if not student_id or not owns_student(student_id):
        return "Unauthorized access", 403

    if skill:
        update_skill_status(student_id, skill, status)

    return redirect(
        url_for("dashboard", student_id=student_id)
    )


# -------------------------------
# PROFILE HISTORY
# -------------------------------

@app.route("/history")
@login_required
def history():

    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT * FROM students
            WHERE account_id = ?
            ORDER BY created_at DESC
            """,
            (session["user_id"],)
        ).fetchall()

    students = []

    for row in rows:
        student = dict(row)

        student["skills"] = [
            item.strip()
            for item in student["skills"].split(",")
            if item.strip()
        ]

        student["interests"] = [
            item.strip()
            for item in student["interests"].split(",")
            if item.strip()
        ]

        students.append(student)

    return render_template("history.html", students=students)


# -------------------------------
# RESUME ANALYZER
# -------------------------------

@app.route("/resume", methods=["GET", "POST"])
@login_required
def resume():

    extracted_skills = []
    results = []
    error = None

    if request.method == "POST":

        uploaded_file = request.files.get("resume")

        if not uploaded_file or not uploaded_file.filename:
            error = "Please select a PDF resume."

        elif not uploaded_file.filename.lower().endswith(".pdf"):
            error = "Only PDF files are supported."

        else:
            try:
                extracted_skills, results = analyze_resume(
                    uploaded_file
                )

                if not extracted_skills:
                    error = (
                        "No recognised skills were found in this resume."
                    )

            except Exception as exc:
                error = str(exc)

    return render_template(
        "resume.html",
        extracted_skills=extracted_skills,
        results=results,
        error=error
    )


# -------------------------------
# UPDATE MILESTONE
# -------------------------------

@app.route("/update-milestone", methods=["POST"])
@login_required
def update_milestone_route():

    student_id = request.form.get("student_id", type=int)
    milestone_id = request.form.get("milestone_id", type=int)
    status = request.form.get("status", "")

    if not student_id or not owns_student(student_id):
        return "Unauthorized access", 403

    if milestone_id:
        update_milestone(student_id, milestone_id, status)

    return redirect(
        url_for("dashboard", student_id=student_id)
    )


if __name__ == "__main__":
    app.run(debug=True, port=5001)
