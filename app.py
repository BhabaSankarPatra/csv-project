from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import pandas as pd
import plotly.express as px, json, os, plotly

from datetime import datetime

app = Flask(__name__)
app.secret_key = "securekey123"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///users.db"
app.config["UPLOAD_FOLDER"] = "uploads"
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

class File(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(200))
    upload_date = db.Column(db.String(200))
    user_id = db.Column(db.Integer)

with app.app_context():
    db.create_all()

def is_logged_in():
    return "user" in session

@app.route("/")
def home():
    return redirect(url_for("login"))

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(username=request.form["username"]).first()
        if user and check_password_hash(user.password, request.form["password"]):
            session["user"] = user.id
            return redirect(url_for("upload"))
        flash("Invalid login")
    return render_template("login.html")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        hashed = generate_password_hash(request.form["password"])
        new_user = User(username=request.form["username"], password=hashed)
        db.session.add(new_user)
        db.session.commit()
        flash("Registered! Login.")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))

@app.route("/upload", methods=["GET","POST"])
def upload():
    if not is_logged_in(): return redirect(url_for("login"))

    if request.method == "POST":
        file = request.files["file"]
        file_path = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
        file.save(file_path)

        db.session.add(File(filename=file.filename, upload_date=str(datetime.now()), user_id=session["user"]))
        db.session.commit()

        session["file_path"] = file_path
        return redirect(url_for("dashboard"))

    return render_template("upload.html")


@app.route("/dashboard")
def dashboard():
    if "file_path" not in session:
        return redirect(url_for("upload"))

    file_path = session["file_path"]
    df = pd.read_csv(file_path)

    # Numeric column
    numeric_cols = df.select_dtypes(include="number").columns
    if len(numeric_cols) == 0:
        return "<h3>No numeric data found — upload a CSV with numbers.</h3>"

    num_col = numeric_cols[0]

    # Bar chart
    bar_fig = px.bar(df, x=df.index, y=num_col, title=f"Bar Chart - {num_col}")
    bar_graph = json.dumps(bar_fig, cls=plotly.utils.PlotlyJSONEncoder)

    # Line chart
    line_fig = px.line(df, x=df.index, y=num_col, title=f"Line Chart - {num_col}")
    line_graph = json.dumps(line_fig, cls=plotly.utils.PlotlyJSONEncoder)

    # Pie chart (categorical)
    cat_cols = df.select_dtypes(include="object").columns
    if len(cat_cols) > 0:
        cat_col = cat_cols[0]
        pie_fig = px.pie(df, names=cat_col, title=f"Pie Chart - {cat_col}")
        pie_graph = json.dumps(pie_fig, cls=plotly.utils.PlotlyJSONEncoder)
    else:
        cat_col = None
        pie_graph = None

    return render_template(
        "dashboard.html",
        bar_graph=bar_graph,
        line_graph=line_graph,
        pie_graph=pie_graph,
        num_col=num_col,
        cat_col=cat_col,
    )


if __name__ == "__main__":
    os.makedirs("uploads", exist_ok=True)
    app.run(debug=True)
