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

from preferences import (
    DIETARY_OPTIONS,
    CUISINE_OPTIONS,
    EXPERIENCE_OPTIONS,
    TIME_OPTIONS,
    get_user_preferences,
    save_user_preferences,
    has_completed_onboarding,
    skip_onboarding
)

auth = Blueprint("auth", __name__)


class User(UserMixin):

    def __init__(self, id, username, email):

        self.id = id
        self.username = username
        self.email = email


def load_user(user_id):

    connection = get_db_connection()

    try:

        user = connection.execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

        if user:

            return User(
                user["id"],
                user["username"],
                user["email"]
            )

        return None

    finally:

        connection.close()


def redirect_after_login(user_id):

    if not has_completed_onboarding(user_id):

        return redirect(
            url_for("auth.onboarding")
        )

    return redirect(url_for("index"))


@auth.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:

        return redirect_after_login(current_user.id)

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

            flash(
                "Please enter a valid email address.",
                "error"
            )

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

                connection.execute("""
                    INSERT INTO users (
                        username,
                        email,
                        password_hash
                    )
                    VALUES (?, ?, ?)
                """, (
                    username,
                    email,
                    password_hash
                ))

                connection.commit()

                flash(
                    "Account created successfully. Please log in.",
                    "success"
                )

                return redirect(url_for("auth.login"))

            except sqlite3.IntegrityError:

                connection.rollback()

                flash(
                    "Username or email already exists.",
                    "error"
                )

            finally:

                connection.close()

    return render_template("register.html")


@auth.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:

        return redirect_after_login(current_user.id)

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get(
            "password", ""
        )

        connection = get_db_connection()

        try:

            user = connection.execute(
                "SELECT * FROM users WHERE email = ?",
                (email,)
            ).fetchone()

        finally:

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

            return redirect_after_login(
                logged_user.id
            )

        flash(
            "Invalid email or password.",
            "error"
        )

    return render_template("login.html")


@auth.route("/onboarding", methods=["GET", "POST"])
@login_required
def onboarding():

    user_id = current_user.id

    if has_completed_onboarding(user_id):

        return redirect(url_for("for_you"))

    preferences = get_user_preferences(user_id)

    if request.method == "POST":

        action = request.form.get("action", "save")

        if action == "skip":

            skip_onboarding(user_id)

            return redirect(
                url_for("for_you", algorithm="hybrid")
            )

        diet = request.form.get(
            "diet", "No preference"
        )

        cuisines = request.form.getlist("cuisines")

        preferred_ingredients = request.form.get(
            "preferred_ingredients", ""
        )

        excluded_ingredients = request.form.get(
            "excluded_ingredients", ""
        )

        experience = request.form.get(
            "experience", "No preference"
        )

        max_time = request.form.get(
            "max_time", "any"
        )

        preferences.update({
            "diet": diet,
            "cuisines": cuisines,
            "preferred_ingredients":
                preferred_ingredients.split(","),
            "excluded_ingredients":
                excluded_ingredients.split(","),
            "experience": experience,
            "max_time": max_time
        })

        try:

            save_user_preferences(
                user_id=user_id,
                diet=diet,
                preferred_ingredients=preferred_ingredients,
                excluded_ingredients=excluded_ingredients,
                cuisines=cuisines,
                experience=experience,
                max_time=max_time
            )

            return redirect(
                url_for("for_you", algorithm="preference")
            )

        except ValueError as error:

            flash(str(error), "error")

    return render_template(
        "onboarding.html",
        preferences=preferences,
        dietary_options=DIETARY_OPTIONS,
        cuisine_options=CUISINE_OPTIONS,
        experience_options=EXPERIENCE_OPTIONS,
        time_options=TIME_OPTIONS
    )


@auth.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    return redirect(url_for("index"))