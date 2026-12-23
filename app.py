from flask import Flask, render_template, request, jsonify, redirect, session
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from sqlalchemy import text
from datetime import date
import os
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

load_dotenv(".env", override=True)

EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "taskflow-development-key")

#Email Configuration

app.config["MAIL_SERVER"] = "smtp.gmail.com"
app.config["MAIL_PORT"] = 587
app.config["MAIL_USE_TLS"] = True
app.config["MAIL_USERNAME"] = EMAIL_ADDRESS
app.config["MAIL_PASSWORD"] = EMAIL_PASSWORD
app.config["MAIL_DEFAULT_SENDER"] = EMAIL_ADDRESS

mail = Mail(app)

print("MAIL USERNAME:", bool(app.config["MAIL_USERNAME"]))
print("MAIL PASSWORD:", bool(app.config["MAIL_PASSWORD"]))

#Database configuration

database_path = os.path.join(app.root_path, "tasks.db")

app.config["SQLALCHEMY_DATABASE_URI"] = (
   "sqlite:///" + database_path.replace("\\", "/")
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

#Initialize SQLAlchemy

db = SQLAlchemy(app)

#User Model

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)


# Register

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            return "Passwords do not match!"

        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:
            return "Email already registered!"

        hashed_password = generate_password_hash(password)

        new_user = User(
            name=name,
            email=email,
            password=hashed_password
        )

        db.session.add(new_user)
        db.session.commit()

        return redirect("/login")

    return render_template("register.html")

#Login

@app.route("/login", methods=["GET", "POST"])
def login():

    if session.get("user_id"):
        return redirect("/")

    if request.method == "POST":

        email = request.form.get("email")
        password = request.form.get("password")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            session["user_id"] = user.id
            session["user_name"] = user.name

            return redirect("/")

        return "Invalid Email or Password!"

    return render_template("login.html")


#Logout

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# Task Model

class Task(db.Model):

    __tablename__ = "tasks"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=True
    )

    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default="")
    date = db.Column(db.String(10), nullable=False)
    time = db.Column(db.String(5), nullable=False)
    reminder_date = db.Column(db.String(10), default="")
    reminder_time = db.Column(db.String(5), default="")
    completed = db.Column(db.Boolean, default=False)

    def to_dict(self):

        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "description": self.description,
            "date": self.date,
            "time": self.time,
            "reminder_date": self.reminder_date,
            "reminder_time": self.reminder_time,
            "completed": self.completed
        }

#Home page

@app.route("/")
def home():
    if "user_id" not in session:
        return redirect("/login")

    return render_template(
    "index.html",
    user_name=session.get("user_name")
)

#Test Email Route

@app.route("/test_email")
def test_email():
    if "user_id" not in session:
        return redirect("/login")

    user = User.query.get(session["user_id"])

    if not user:
        return "User not found"

    try:

        msg = Message(
        subject="TaskFlow - Test Email",
        sender=app.config["MAIL_USERNAME"],
        recipients=[user.email],
        body="Your TaskFlow email connection is working successfully."
        )
        mail.send(msg)
        return "Test email sent successfully! Check your Gmail."

    except Exception as e:

        print("Email Error:", repr(e), flush=True)

        return f"Email Error: {str(e)}", 500

#Automatic Email Reminder Route

@app.route("/send_reminder_email/<int:task_id>")
def send_reminder_email(task_id):
    if "user_id" not in session:
        return jsonify({"error": "Please login"}), 401
    task = Task.query.filter_by(
    id=task_id,
    user_id=session["user_id"]
).first()

    if not task:
        return jsonify({"error": "Task not found"}), 404

    user = User.query.get(session["user_id"])

    if not user:
        return jsonify({"error": "User not found"}), 404

    try:

        msg = Message(
        subject="TaskFlow - Task Reminder",
        sender=app.config["MAIL_USERNAME"],
        recipients=[user.email],
        body=f"""

        Hello {user.name},

        This is your TaskFlow reminder.

        Task: {task.name}

        Description: {task.description}

        Due Date: {task.date}

        Due Time: {task.time}

        Please complete your task on time.

        Regards,
        TaskFlow
        """)
        mail.send(msg)

        return jsonify({
        "message": "Reminder email sent successfully"
    })

    except Exception as e:

        print("Reminder Email Error:", repr(e), flush=True)

        return jsonify({
        "error": "Email sending failed"
        }), 500

#Display all tasks

@app.route("/tasks", methods=["GET"])
def get_tasks():
    if "user_id" not in session:
        return jsonify({"error": "Please login"}), 401

    tasks = Task.query.filter_by(
    user_id=session["user_id"]
    ).order_by(Task.id.desc()).all()
    return jsonify([task.to_dict() for task in tasks])

#Upcoming tasks

@app.route("/upcoming_tasks", methods=["GET"])
def upcoming_tasks():
    if "user_id" not in session:
        return jsonify({"error": "Please login"}), 401

    today = date.today().isoformat()

    tasks = Task.query.filter(
    Task.user_id == session["user_id"],
    Task.date >= today,
    Task.completed.is_(False)
    ).order_by(Task.date.asc(), Task.time.asc()).all()

    return jsonify([task.to_dict() for task in tasks])

#Add task

@app.route("/add_task", methods=["POST"])
def add_task():
    if "user_id" not in session:
        return jsonify({"error": "Please login"}), 401

    data = request.get_json(silent=True) or {}

    if not all(data.get(key) for key in ("name", "date", "time")):
        return jsonify({"error": "Required fields are missing"}), 400

    new_task = Task(
    user_id=session["user_id"],
    name=data["name"],
    date=data["date"],
    time=data["time"],
    description=data.get("description", ""),
    reminder_date=data.get("reminder_date", ""),
    reminder_time=data.get("reminder_time", "")
    )

    db.session.add(new_task)
    db.session.commit()

    return jsonify({
    "message": "Task added successfully",
    "task": new_task.to_dict()
    }), 201

#Delete task

@app.route("/delete_task/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    if "user_id" not in session:
        return jsonify({"error": "Please login"}), 401

    task = Task.query.filter_by(
    id=task_id,
    user_id=session["user_id"]
    ).first()

    if task is None:
        return jsonify({"error": "Task not found"}), 404

    db.session.delete(task)
    db.session.commit()

    return jsonify({"message": "Task deleted successfully"})

#Complete task

@app.route("/complete_task/<int:task_id>", methods=["PUT"] )
def complete_task(task_id):
    if "user_id" not in session:
        return jsonify({"error": "Please login"}), 401

    task = Task.query.filter_by(
    id=task_id,
    user_id=session["user_id"]
    ).first()

    if task is None:
        return jsonify({"error": "Task not found"}), 404

    task.completed = not task.completed

    db.session.commit()

    return jsonify({
    "message": "Task updated successfully",
    "completed": task.completed
    })

# Edit Task

@app.route("/edit_task/<int:task_id>", methods=["GET", "POST"])
def edit_task(task_id):

    if "user_id" not in session:
        return redirect("/login")

    task = Task.query.filter_by(
        id=task_id,
        user_id=session["user_id"]
    ).first()

    if task is None:
        return "Task not found", 404

    if request.method == "POST":

        task.name = request.form.get("task_name", "")
        task.description = request.form.get("description", "")
        task.date = request.form.get("due_date", "")
        task.time = request.form.get("due_time", "")
        task.reminder_date = request.form.get("reminder_date", "")
        task.reminder_time = request.form.get("reminder_time", "")

        db.session.commit()

        return redirect("/")

    return render_template("edit_task.html", task=task)
  
# Database Initialization

def initialize_database():
    with app.app_context():

        db.create_all()
        print("DATABASE PATH:", database_path, flush=True)

        print("DATABASE TABLES:", db.metadata.tables.keys(), flush=True)

        inspector = db.inspect(db.engine)

        print("ACTUAL TABLES:", inspector.get_table_names(), flush=True)
        print("Database tables created successfully!", flush=True)

        columns = db.session.execute(
            text("PRAGMA table_info(tasks)")
        ).fetchall()

        column_names = [column[1] for column in columns]

        if "user_id" not in column_names:
            db.session.execute(
                text("ALTER TABLE tasks ADD COLUMN user_id INTEGER")
            )
            db.session.commit()

            print("User ID column added successfully!", flush=True)

        old_user = User.query.filter_by(
            email="Kurmindlaashwitha@gmail.com"
        ).first()

        if old_user:
            Task.query.filter_by(
                user_id=None
            ).update({
                "user_id": old_user.id
            })

            db.session.commit()

            print("Old tasks assigned successfully!", flush=True)
        else:
            print("Old user account not found!", flush=True)


initialize_database()


if __name__ == "__main__":
    app.run(debug=True)