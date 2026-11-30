import os
import secrets

from pathlib import Path

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    abort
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

from search_history import (
    save_search,
    get_user_search_history,
    get_search_by_id,
    delete_search,
    clear_search_history
)

from personalized_recommender import (
    recommend_personalized_recipes
)

from popularity_recommender import (
    recommend_popular_recipes
)

from collaborative_recommender import (
    recommend_knn_recipes
)

from svd_recommender import (
    recommend_svd_recipes
)

from hybrid_recommender import (
    recommend_hybrid_recipes,
    recommend_random_recipes
)


# =========================================
# FLASK APPLICATION
# =========================================

app = Flask(__name__)


# =========================================
# SECRET KEY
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
# DATABASE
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
# HOME PAGE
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

        search_id = request.form.get(

            "search_id",

            type=int

        )

        if search_id is not None:

            previous_search = get_search_by_id(

                current_user.id,

                search_id

            )

            if previous_search is None:
                abort(404)

            ingredients = previous_search[
                "ingredients"
            ]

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

                save_search(

                    current_user.id,

                    ingredients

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


# =========================================
# FOR YOU - RECOMMENDATION ALGORITHMS
# =========================================

@app.route("/for-you")
@login_required
def for_you():

    algorithm = request.args.get(

        "algorithm",

        "hybrid"

    )

    top_n = request.args.get(

        "top_n",

        10,

        type=int

    )

    top_n = max(1, min(top_n, 20))

    algorithms = {

        "hybrid": "Hybrid Filtering",

        "content": "Personalized Content-Based",

        "popularity": "Popularity-Based",

        "knn": "Collaborative Filtering - KNN",

        "svd": "Collaborative Filtering - SVD"

    }

    if algorithm not in algorithms:

        algorithm = "hybrid"

    fallback_message = None

    if algorithm == "content":

        recipes = recommend_personalized_recipes(

            current_user.id,

            top_n=top_n

        )

    elif algorithm == "popularity":

        recipes = recommend_popular_recipes(

            top_n=top_n

        )

    elif algorithm == "knn":

        recipes = recommend_knn_recipes(

            current_user.id,

            top_n=top_n

        )

    elif algorithm == "svd":

        recipes = recommend_svd_recipes(

            current_user.id,

            top_n=top_n

        )

    else:

        recipes = recommend_hybrid_recipes(

            current_user.id,

            top_n=top_n

        )

    # Cold Start fallback

    if not recipes:

        recipes = recommend_popular_recipes(

            top_n=top_n

        )

        if recipes:

            fallback_message = (
                "There is not enough data for the selected "
                "algorithm. Showing popular recipes instead."
            )

        else:

            recipes = recommend_random_recipes(

                top_n=top_n

            )

            fallback_message = (
                "There are not enough ratings yet. "
                "Discover new recipes and rate your favorites."
            )

    for recipe in recipes:

        add_user_recipe_information(recipe)

    return render_template(

        "for_you.html",

        recipes=recipes,

        algorithm=algorithm,

        algorithms=algorithms,

        top_n=top_n,

        fallback_message=fallback_message

    )


# =========================================
# SAVE RATING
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
# REMOVE RATING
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
# MY RATINGS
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

        recipe["rated_at"] = rating[
            "created_at"
        ]

        rated_recipes.append(recipe)

    return render_template(

        "my_ratings.html",

        recipes=rated_recipes,

        total_ratings=len(rated_recipes)

    )


# =========================================
# ADD FAVORITE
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
# REMOVE FAVORITE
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
# MY FAVORITES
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

        recipe["saved_at"] = favorite[
            "created_at"
        ]

        favorite_recipes.append(recipe)

    return render_template(

        "my_favorites.html",

        recipes=favorite_recipes,

        total_favorites=len(favorite_recipes)

    )


# =========================================
# SEARCH HISTORY
# =========================================

@app.route("/search-history")
@login_required
def search_history():

    searches = get_user_search_history(
        current_user.id
    )

    return render_template(

        "search_history.html",

        searches=searches,

        total_searches=len(searches)

    )


# =========================================
# DELETE SEARCH
# =========================================

@app.route(
    "/api/search-history/<int:search_id>",
    methods=["DELETE"]
)
@login_required
def remove_search(search_id):

    deleted = delete_search(

        current_user.id,

        search_id

    )

    if not deleted:

        return jsonify({
            "error": "Search not found."
        }), 404

    return jsonify({

        "success": True,

        "message": "Search removed successfully."

    })


# =========================================
# CLEAR SEARCH HISTORY
# =========================================

@app.route(
    "/api/search-history",
    methods=["DELETE"]
)
@login_required
def remove_all_searches():

    clear_search_history(
        current_user.id
    )

    return jsonify({

        "success": True,

        "message": "Search history cleared."

    })


# =========================================
# RUN APPLICATION
# =========================================

if __name__ == "__main__":

    app.run(debug=True)