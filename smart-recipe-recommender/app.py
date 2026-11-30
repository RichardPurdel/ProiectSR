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

from favorites import (
    add_favorite,
    remove_favorite,
    is_favorite,
    get_user_favorites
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
# RECIPE USER INFORMATION
# =========================================

def add_user_recipe_information(recipe):

    recipe_id = recipe["id"]

    recipe["user_rating"] = get_user_rating(
        current_user.id,
        recipe_id
    )

    rating_info = get_recipe_rating(recipe_id)

    recipe["average_rating"] = rating_info[
        "average_rating"
    ]

    recipe["rating_count"] = rating_info[
        "rating_count"
    ]

    recipe["is_favorite"] = is_favorite(
        current_user.id,
        recipe_id
    )

    return recipe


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

                translated_ingredients = (
                    translate_ingredients(ingredients)
                )

            except ValueError as error:

                translation_error = str(error)

            else:

                recommendations = recommend_recipes(
                    translated_ingredients,
                    top_n
                )

                for recipe in recommendations:

                    add_user_recipe_information(recipe)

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

    if not df["ID"].eq(recipe_id).any():

        return jsonify({
            "error": "Recipe not found."
        }), 404

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "error": "Invalid request."
        }), 400

    rating = data.get("rating")

    if type(rating) is not int or rating not in range(1, 6):

        return jsonify({
            "error": "Rating must be between 1 and 5."
        }), 400

    save_rating(
        current_user.id,
        recipe_id,
        rating
    )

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

    if not df["ID"].eq(recipe_id).any():

        return jsonify({
            "error": "Recipe not found."
        }), 404

    delete_rating(
        current_user.id,
        recipe_id
    )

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

    user_ratings = get_user_ratings(
        current_user.id
    )

    rated_recipes = []

    for rating in user_ratings:

        recipe = get_recipe_by_id(
            rating["recipe_id"]
        )

        if recipe is None:
            continue

        add_user_recipe_information(recipe)

        recipe["rated_at"] = rating["created_at"]

        rated_recipes.append(recipe)

    return render_template(

        "my_ratings.html",

        recipes=rated_recipes,

        total_ratings=len(rated_recipes)

    )


# =========================================
# ADD RECIPE TO FAVORITES
# =========================================

@app.route(
    "/api/favorites/<int:recipe_id>",
    methods=["POST"]
)
@login_required
def add_recipe_favorite(recipe_id):

    if not df["ID"].eq(recipe_id).any():

        return jsonify({
            "error": "Recipe not found."
        }), 404

    add_favorite(
        current_user.id,
        recipe_id
    )

    return jsonify({

        "success": True,

        "is_favorite": True,

        "message": "Recipe added to favorites."

    })


# =========================================
# REMOVE RECIPE FROM FAVORITES
# =========================================

@app.route(
    "/api/favorites/<int:recipe_id>",
    methods=["DELETE"]
)
@login_required
def remove_recipe_favorite(recipe_id):

    if not df["ID"].eq(recipe_id).any():

        return jsonify({
            "error": "Recipe not found."
        }), 404

    remove_favorite(
        current_user.id,
        recipe_id
    )

    return jsonify({

        "success": True,

        "is_favorite": False,

        "message": "Recipe removed from favorites."

    })


# =========================================
# MY FAVORITES PAGE
# =========================================

@app.route("/my-favorites")
@login_required
def my_favorites():

    user_favorites = get_user_favorites(
        current_user.id
    )

    favorite_recipes = []

    for favorite in user_favorites:

        recipe = get_recipe_by_id(
            favorite["recipe_id"]
        )

        if recipe is None:
            continue

        add_user_recipe_information(recipe)

        recipe["saved_at"] = favorite["created_at"]

        favorite_recipes.append(recipe)

    return render_template(

        "my_favorites.html",

        recipes=favorite_recipes,

        total_favorites=len(favorite_recipes)

    )


# =========================================
# RUN APPLICATION
# =========================================

if __name__ == "__main__":

    app.run(debug=True)