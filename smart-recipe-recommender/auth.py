import sqlite3

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import (
    UserMixin,
    login_user,
    logout_user,
    login_required,
    current_user
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from database import get_db_connection


auth = Blueprint("auth", __name__)


# 1. Modelul utilizatorului

class User(UserMixin):

    def __init__(self, id, username, email):

        self.id = id
        self.username = username
        self.email = email


# 2. Incarcarea utilizatorului din baza de date

def load_user(user_id):

    connection = get_db_connection()

    user = connection.execute(
        "SELECT * FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    connection.close()

    if user:

        return User(
            user["id"],
            user["username"],
            user["email"]
        )

    return None


# 3. Inregistrarea unui utilizator

@auth.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip()

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if not username or not email or not password:

            flash("Please complete all fields.", "error")

        elif len(username) < 3 or len(username) > 50:

            flash(
                "Username must contain between 3 and 50 characters.",
                "error"
            )

        elif "@" not in email or len(email) > 254:

            flash("Please enter a valid email address.", "error")

        elif len(password) < 8 or len(password) > 128:

            flash(
                "Password must contain between 8 and 128 characters.",
                "error"
            )

        elif password != confirm_password:

            flash("Passwords do not match.", "error")

        else:

            connection = get_db_connection()

            try:

                password_hash = generate_password_hash(
                    password
                )

                connection.execute(
                    """
                    INSERT INTO users (
                        username,
                        email,
                        password_hash
                    )
                    VALUES (?, ?, ?)
                    """,
                    (username, email, password_hash)
                )

                connection.commit()

                flash(
                    "Account created successfully. Please log in.",
                    "success"
                )

                return redirect(
                    url_for("auth.login")
                )

            except sqlite3.IntegrityError:

                connection.rollback()

                flash(
                    "Username or email already exists.",
                    "error"
                )

            finally:

                connection.close()

    return render_template("register.html")


# 4. Autentificarea utilizatorului

@auth.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        connection = get_db_connection()

        user = connection.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        connection.close()

        if user and check_password_hash(
            user["password_hash"],
            password
        ):

            logged_user = User(
                user["id"],
                user["username"],
                user["email"]
            )

            login_user(logged_user)

            return redirect(url_for("index"))

        flash(
            "Invalid email or password.",
            "error"
        )

    return render_template("login.html")


# 5. Deconectarea utilizatorului

@auth.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    return redirect(url_for("index"))