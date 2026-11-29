import os
import secrets

from pathlib import Path
from flask import Flask, render_template, request
from flask_login import LoginManager, login_required

from recommender import recommend_recipes
from database import init_db
from auth import auth, load_user
from translator import translate_ingredients


# 1. Initializarea aplicatiei Flask

app = Flask(__name__)


# 2. Configurarea automata a cheii secrete

instance_dir = Path(app.instance_path)

instance_dir.mkdir(parents=True, exist_ok=True)

secret_key_file = instance_dir / "secret_key.txt"

if os.environ.get("SECRET_KEY"):

    app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]

else:

    if not secret_key_file.exists():

        secret_key_file.write_text(
            secrets.token_hex(32),
            encoding="utf-8"
        )

    app.config["SECRET_KEY"] = secret_key_file.read_text(
        encoding="utf-8"
    ).strip()


# 3. Initializarea bazei de date

init_db()


# 4. Configurarea autentificarii

login_manager = LoginManager()

login_manager.init_app(app)

login_manager.login_view = "auth.login"

login_manager.login_message = None

login_manager.user_loader(load_user)


# 5. Inregistrarea rutelor de autentificare

app.register_blueprint(auth)


# 6. Pagina principala

@app.route("/", methods=["GET", "POST"])
@login_required
def index():

    ingredients = ""

    translated_ingredients = ""

    recommendations = []

    top_n = 5

    searched = False

    translation_error = None

    if request.method == "POST":

        ingredients = request.form.get(
            "ingredients", ""
        ).strip()

        top_n = request.form.get(
            "top_n", 5, type=int
        )

        top_n = max(1, min(top_n, 20))

        if ingredients:

            try:

                # Traducerea ingredientelor in engleza

                translated_ingredients = translate_ingredients(
                    ingredients
                )

            except ValueError as error:

                translation_error = str(error)

            else:

                # Generarea recomandarilor

                recommendations = recommend_recipes(
                    translated_ingredients,
                    top_n
                )

                searched = True

    return render_template(
        "index.html",
        ingredients=ingredients,
        translated_ingredients=translated_ingredients,
        recommendations=recommendations,
        top_n=top_n,
        searched=searched,
        translation_error=translation_error
    )


# 7. Pornirea aplicatiei

if __name__ == "__main__":

    app.run(debug=True)