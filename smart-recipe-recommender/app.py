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

from preferences import get_user_preferences

from preference_recommender import (
    recommend_preference_recipes,
    has_active_preferences,
    matches_diet,
    matches_excluded_ingredients,
    get_effective_max_time
)

from recommender import matches_time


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
# FILTER RECIPES USING USER PREFERENCES
# =========================================

def filter_recipes_by_preferences(
    recipes,
    preferences,
    max_time=None
):

    filtered_recipes = []

    effective_max_time = get_effective_max_time(
        preferences["max_time"],
        max_time
    )

    for recipe in recipes:

        ingredients = str(
            recipe.get(
                "cleaned_ingredients",
                recipe.get("ingredients", [])
            )
        ).lower()

        if not matches_diet(
            ingredients,
            preferences["diet"]
        ):

            continue

        if not matches_excluded_ingredients(
            ingredients,
            preferences["excluded_ingredients"]
        ):

            continue

        if not matches_time(
            recipe["id"],
            effective_max_time
        ):

            continue

        filtered_recipes.append(recipe)

    return filtered_recipes


# =========================================
# HOME PAGE
# =========================================

@app.route("/", methods=["GET", "POST"])
@login_required
def index():

    max_time = request.form.get(
        "max_time",
        type=int
    )

    if max_time not in (15, 30, 60, 120):

        max_time = None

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
                    top_n,
                    max_time=max_time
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

        max_time=max_time,

        translation_error=translation_error

    )


# =========================================
# FOR YOU - RECOMMENDATION ALGORITHMS
# =========================================

@app.route("/for-you")
@login_required
def for_you():

    user_id = current_user.id

    preferences = get_user_preferences(user_id)

    active_preferences = has_active_preferences(
        user_id
    )

    user_ratings = get_user_ratings(user_id)

    user_favorites = get_user_favorites(user_id)

    new_user = (
        not user_ratings
        and not user_favorites
    )

    interacted_ids = {

        item["recipe_id"]

        for item in user_ratings

    } | {

        item["recipe_id"]

        for item in user_favorites

    }

    # =====================================
    # AVAILABLE RECOMMENDATION METHODS
    # =====================================

    methods = {

        "hybrid": (
            "Just for you",
            "Hybrid Filtering",
            "A mix of recommendations based on your taste."
        ),

        "preference": (
            "Based on your preferences",
            "Preference-Based",
            "Recipes matching your selected preferences."
        ),

        "content": (
            "Based on your favorites",
            "Personalized Content-Based",
            "Recipes similar to those you enjoyed or saved."
        ),

        "popularity": (
            "Popular recipes",
            "Popularity-Based",
            "Explore community favorites."
        ),

        "knn": (
            "People with similar tastes",
            "KNN",
            "Explore recipes enjoyed by similar users."
        ),

        "svd": (
            "Discover something new",
            "SVD",
            "Discover recipes using patterns in community ratings."
        )

    }

    algorithm = request.args.get(
        "algorithm",
        "hybrid"
    )

    if algorithm not in methods:

        algorithm = "hybrid"

    top_n = request.args.get(
        "top_n",
        10,
        type=int
    )

    top_n = max(1, min(20, top_n))

    max_time = request.args.get(
        "max_time",
        type=int
    )

    if max_time not in (15, 30, 60, 120):

        max_time = None

    show_technical = (
        request.args.get("show_technical") == "1"
    )

    effective_max_time = max_time

    if active_preferences:

        effective_max_time = get_effective_max_time(
            preferences["max_time"],
            max_time
        )

    kwargs = dict(
        top_n=top_n,
        max_time=effective_max_time
    )

    # Retrieve additional candidates when
    # dietary filters must be applied.

    candidate_kwargs = dict(
        top_n=100 if active_preferences else top_n,
        max_time=effective_max_time
    )

    functions = {

        "hybrid": recommend_hybrid_recipes,

        "content": recommend_personalized_recipes,

        "knn": recommend_knn_recipes,

        "svd": recommend_svd_recipes

    }

    fallback_message = None

    results_title = methods[algorithm][0]

    recipes = []

    # =====================================
    # COLD START - PREFERENCE BASED
    # =====================================

    if algorithm == "preference" or (
        new_user
        and algorithm == "hybrid"
        and active_preferences
    ):

        if active_preferences:

            recipes = recommend_preference_recipes(

                user_id=user_id,

                excluded_ids=interacted_ids,

                **kwargs

            )

            results_title = (
                "Recipes matching your preferences"
            )

            if new_user:

                fallback_message = (
                    "Your recommendations are based on "
                    "the preferences you selected during "
                    "your first login. Rate and save recipes "
                    "to make future recommendations even "
                    "more personalized."
                )

        else:

            fallback_message = (
                "You have not selected any active "
                "preferences. Explore community favorites "
                "while we learn more about your taste."
            )

    # =====================================
    # COLD START - POPULARITY BASED
    # =====================================

    elif algorithm == "popularity" or (
        new_user
        and algorithm == "hybrid"
        and not active_preferences
    ):

        recipes = recommend_popular_recipes(
            **candidate_kwargs
        )

        results_title = "Popular recipes"

        if new_user:

            fallback_message = (
                "We're still getting to know your taste. "
                "These recommendations are based on "
                "community ratings. Rate or save recipes "
                "to personalize your recommendations."
            )

    # =====================================
    # OTHER RECOMMENDATION ALGORITHMS
    # =====================================

    else:

        recipes = functions[algorithm](

            user_id,

            **candidate_kwargs

        )

    # =====================================
    # APPLY SAVED USER PREFERENCES
    # =====================================

    if active_preferences:

        recipes = filter_recipes_by_preferences(

            recipes,

            preferences,

            max_time

        )

    recipes = recipes[:top_n]

    # =====================================
    # PREFERENCE FALLBACK
    # =====================================

    if not recipes and active_preferences:

        recipes = recommend_preference_recipes(

            user_id=user_id,

            excluded_ids=interacted_ids,

            **kwargs

        )

        if recipes:

            results_title = (
                "Recipes matching your preferences"
            )

            fallback_message = (
                "The selected method does not have enough "
                "matching recommendations yet. These recipes "
                "are based on your saved preferences."
            )

    # =====================================
    # POPULARITY FALLBACK
    # =====================================

    if not recipes and not active_preferences:

        recipes = recommend_popular_recipes(
            **kwargs
        )

        if recipes:

            results_title = "Popular recipes"

            fallback_message = (
                "No matching recommendations from this "
                "method. Explore community favorites instead."
            )

    # =====================================
    # DISCOVERY FALLBACK
    # =====================================

    if not active_preferences and (

        not recipes

        or (
            new_user
            and len(recipes) < top_n
        )

    ):

        excluded_ids = interacted_ids | {

            recipe["id"]

            for recipe in recipes

        }

        extra = recommend_random_recipes(

            top_n=top_n - len(recipes),

            excluded_ids=excluded_ids,

            max_time=effective_max_time

        )

        if extra:

            recipes.extend(extra)

            results_title = "Recipes to explore"

            fallback_message = (
                "Explore recipes while we learn more "
                "about your taste. Community ratings "
                "are not yet sufficient to provide "
                "all requested recommendations."
            )

    # =====================================
    # EMPTY STATE
    # =====================================

    if not recipes:

        if active_preferences:

            fallback_message = (
                "No recipes match your saved preferences "
                "and available time. Your dietary restrictions "
                "and excluded ingredients have not been ignored."
            )

        else:

            fallback_message = (
                "No recipes match your selected time. "
                "Try a longer duration."
            )

    elif active_preferences and len(recipes) < top_n:

        fallback_message = (
            f"Only {len(recipes)} matching recommendations "
            "are available. Your selected restrictions "
            "have been preserved."
        )

    # =====================================
    # RECIPE DISPLAY INFORMATION
    # =====================================

    for recipe in recipes:

        add_user_recipe_information(recipe)

        kind = recipe.get(
            "recommendation_type",
            ""
        )

        score = recipe.get("score")

        # Preference-Based

        if kind == "Preference-Based":

            label = "Matches your preferences"

            reason = (
                "Recommended using your selected dietary "
                "preferences, favorite cuisines, ingredients, "
                "cooking experience and available time."
            )

            display = f"{score:.1f}% preference match"

        # Popularity-Based

        elif kind == "Popularity-Based":

            label = "Community favorite"

            reason = (
                "Recommended based on community ratings."
            )

            display = f"★ {score:.2f}/5"

        # Cold Start Popularity

        elif kind == "Cold Start - Popularity":

            label = "Community favorite"

            reason = (
                "Recommended based on community ratings."
            )

            display = f"★ {1 + score * .04:.2f}/5"

        # Random Discovery

        elif score is None:

            label = "Discover recipe"

            reason = (
                "Explore this recipe and tell us "
                "what you think."
            )

            display = "Discover recipe"

        # Content-Based

        elif kind in (

            "Personalized Content-Based",

            "Content-Based"

        ):

            label = "Inspired by your taste"

            reason = (
                "Similar ingredients to recipes "
                "you enjoyed or saved."
            )

            display = f"{score:.1f}% similarity"

        # Collaborative Filtering

        elif kind.startswith(
            "Collaborative Filtering"
        ):

            label = "Picked for you"

            reason = (
                "Based on patterns in community ratings."
            )

            display = f"Predicted: {score:.2f}/5"

        # Hybrid Filtering

        else:

            label = "Picked for you"

            reason = recipe.get(
                "reason",
                "Based on available taste and "
                "community information."
            )

            display = (
                f"{score:.1f}% recommendation score"
            )

        recipe.update({

            "display_type": label,

            "display_reason": reason,

            "display_score": display

        })

    return render_template(

        "for_you.html",

        recipes=recipes,

        algorithm=algorithm,

        methods=methods,

        top_n=top_n,

        max_time=max_time,

        effective_max_time=effective_max_time,

        show_technical=show_technical,

        fallback_message=fallback_message,

        results_title=results_title,

        preferences=preferences,

        active_preferences=active_preferences,

        new_user=new_user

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