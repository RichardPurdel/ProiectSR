from database import get_db_connection

from recommender import (
    get_recipe_by_id,
    matches_time
)


# =========================================
# POPULARITY SCORES
# =========================================

def get_popularity_scores(
    excluded_ids=None,
    m=5
):

    excluded_ids = set(excluded_ids or [])

    connection = get_db_connection()

    try:

        result = connection.execute("""
            SELECT AVG(rating) AS global_average
            FROM ratings
        """).fetchone()

        global_average = result["global_average"]

        if global_average is None:
            return {}

        rows = connection.execute("""
            SELECT
                recipe_id,
                AVG(rating) AS average_rating,
                COUNT(*) AS rating_count
            FROM ratings
            GROUP BY recipe_id
        """).fetchall()

        scores = {}

        for row in rows:

            recipe_id = int(row["recipe_id"])

            if recipe_id in excluded_ids:
                continue

            average_rating = row["average_rating"]

            rating_count = row["rating_count"]

            weighted_rating = (
                rating_count * average_rating
                + m * global_average
            ) / (rating_count + m)

            scores[recipe_id] = weighted_rating

        return scores

    finally:

        connection.close()


# =========================================
# POPULAR RECOMMENDATIONS
# =========================================

def recommend_popular_recipes(
    top_n=10,
    excluded_ids=None,
    max_time=None
):

    scores = get_popularity_scores(
        excluded_ids
    )

    sorted_recipes = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    recommendations = []

    for recipe_id, score in sorted_recipes:

        if not matches_time(recipe_id, max_time):
            continue

        recipe = get_recipe_by_id(recipe_id)

        if recipe is None:
            continue

        recipe["score"] = round(score, 2)

        recipe["recommendation_type"] = (
            "Popularity-Based"
        )

        recommendations.append(recipe)

        if len(recommendations) >= top_n:
            break

    return recommendations