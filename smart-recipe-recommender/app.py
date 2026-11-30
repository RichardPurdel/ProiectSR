import os
import secrets

from pathlib import Path

from flask import (
    Flask,
    render_template,
    request,
    jsonify
)

from flask_login import (
    LoginManager,
    login_required,
    current_user
)

from recommender import (
    recommend_recipes,
    get_recipe_by_id,
    df
)

from database import init_db

from auth import auth, load_user

from translator import translate_ingredients

from ratings import (
    save_rating,
    get_user_rating,
    delete_rating,
    get_recipe_rating,
    get_user_ratings
)


# =========================================
# FLASK APPLICATION
# =========================================

app = Flask(__name__)


# =========================================
# SECRET KEY CONFIGURATION
# =========================================

instance_dir = Path(app.instance_path)

instance_dir.mkdir(
    parents=True,
    exist_ok=True
)

secret_key_file = instance_dir / "secret_key.txt"

if os.environ.get("SECRET_KEY"):

    app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]

else:

    if not secret_key_file.exists():

        secret_key_file.write_text(
            secrets.token_hex(32),
            encoding="utf-8"
        )

    app.config["SECRET_KEY"] = (
        secret_key_file.read_text(
            encoding="utf-8"
        ).strip()
    )


# =========================================
# DATABASE INITIALIZATION
# =========================================

init_db()


# =========================================
# LOGIN MANAGER
# =========================================

login_manager = LoginManager()

login_manager.init_app(app)

login_manager.login_view = "auth.login"

login_manager.login_message = None

login_manager.user_loader(load_user)


# =========================================
# AUTHENTICATION BLUEPRINT
# =========================================

app.register_blueprint(auth)


# =========================================
# HOME PAGE AND RECOMMENDATIONS
# =========================================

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
            "ingredients",
            ""
        ).strip()

        top_n = request.form.get(
            "top_n",
            5,
            type=int
        )

        top_n = max(1, min(top_n, 20))

        if ingredients:

            try:

                # Translate ingredients into English

                translated_ingredients = (
                    translate_ingredients(ingredients)
                )

            except ValueError as error:

                translation_error = str(error)

            else:

                # Generate recipe recommendations

                recommendations = recommend_recipes(
                    translated_ingredients,
                    top_n
                )

                # Add rating information to each recipe

                for recipe in recommendations:

                    recipe["user_rating"] = get_user_rating(
                        current_user.id,
                        recipe["id"]
                    )

                    rating_info = get_recipe_rating(
                        recipe["id"]
                    )

                    recipe["average_rating"] = rating_info[
                        "average_rating"
                    ]

                    recipe["rating_count"] = rating_info[
                        "rating_count"
                    ]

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


# =========================================
# SAVE OR UPDATE RECIPE RATING
# =========================================

@app.route(
    "/api/ratings/<int:recipe_id>",
    methods=["POST"]
)
@login_required
def rate_recipe(recipe_id):

    # Validate recipe ID

    if not df["ID"].eq(recipe_id).any():

        return jsonify({
            "error": "Recipe not found."
        }), 404

    # Read JSON request

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "error": "Invalid request."
        }), 400

    rating = data.get("rating")

    # Validate rating value

    if type(rating) is not int or rating not in range(1, 6):

        return jsonify({
            "error": "Rating must be between 1 and 5."
        }), 400

    # Save or update rating

    save_rating(
        current_user.id,
        recipe_id,
        rating
    )

    # Calculate updated average rating

    rating_info = get_recipe_rating(recipe_id)

    return jsonify({

        "success": True,

        "user_rating": rating,

        "average_rating": rating_info["average_rating"],

        "rating_count": rating_info["rating_count"]

    })


# =========================================
# REMOVE RECIPE RATING
# =========================================

@app.route(
    "/api/ratings/<int:recipe_id>",
    methods=["DELETE"]
)
@login_required
def remove_recipe_rating(recipe_id):

    # Validate recipe ID

    if not df["ID"].eq(recipe_id).any():

        return jsonify({
            "error": "Recipe not found."
        }), 404

    # Remove the current user's rating

    delete_rating(
        current_user.id,
        recipe_id
    )

    # Recalculate average rating

    rating_info = get_recipe_rating(recipe_id)

    return jsonify({

        "success": True,

        "user_rating": None,

        "average_rating": rating_info["average_rating"],

        "rating_count": rating_info["rating_count"]

    })


# =========================================
# MY RATINGS PAGE
# =========================================

@app.route("/my-ratings")
@login_required
def my_ratings():

    # Get all ratings for the current user

    user_ratings = get_user_ratings(
        current_user.id
    )

    rated_recipes = []

    for rating in user_ratings:

        # Get recipe information from the dataset

        recipe = get_recipe_by_id(
            rating["recipe_id"]
        )

        if recipe is None:
            continue

        # Add personal rating

        recipe["user_rating"] = rating["rating"]

        # Add rating creation date

        recipe["rated_at"] = rating["created_at"]

        # Get average recipe rating

        rating_info = get_recipe_rating(
            recipe["id"]
        )

        recipe["average_rating"] = rating_info[
            "average_rating"
        ]

        recipe["rating_count"] = rating_info[
            "rating_count"
        ]

        # Add recipe to the list

        rated_recipes.append(recipe)

    return render_template(

        "my_ratings.html",

        recipes=rated_recipes,

        total_ratings=len(rated_recipes)

    )


# =========================================
# RUN APPLICATION
# =========================================

if __name__ == "__main__":

    app.run(debug=True)