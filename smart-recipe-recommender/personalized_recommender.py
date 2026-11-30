import numpy as np

from sklearn.metrics.pairwise import cosine_similarity

from recommender import (
    df,
    tfidf_matrix,
    get_recipe_by_id,
    matches_time
)

from ratings import get_user_ratings
from favorites import get_user_favorites


# =========================================
# RECIPE ID TO MATRIX INDEX
# =========================================

RECIPE_INDEX = {
    int(recipe_id): index
    for index, recipe_id in enumerate(df["ID"])
}


# =========================================
# RATING WEIGHTS
# =========================================

RATING_WEIGHTS = {
    1: -2.0,
    2: -1.0,
    3: 0.0,
    4: 1.0,
    5: 2.0
}

FAVORITE_WEIGHT = 1.0


# =========================================
# GET USER INTERACTIONS
# =========================================

def get_user_interactions(user_id):

    ratings = get_user_ratings(user_id)

    favorites = get_user_favorites(user_id)

    recipe_weights = {}

    interacted_recipes = set()

    for rating in ratings:

        recipe_id = int(rating["recipe_id"])

        rating_value = int(rating["rating"])

        interacted_recipes.add(recipe_id)

        recipe_weights[recipe_id] = (
            RATING_WEIGHTS.get(rating_value, 0.0)
        )

    for favorite in favorites:

        recipe_id = int(favorite["recipe_id"])

        interacted_recipes.add(recipe_id)

        recipe_weights[recipe_id] = (
            recipe_weights.get(recipe_id, 0.0)
            + FAVORITE_WEIGHT
        )

    return recipe_weights, interacted_recipes


# =========================================
# BUILD USER PROFILE
# =========================================

def build_user_profile(recipe_weights):

    indices = []

    weights = []

    has_positive_interaction = False

    for recipe_id, weight in recipe_weights.items():

        if recipe_id not in RECIPE_INDEX:
            continue

        if weight == 0:
            continue

        if weight > 0:
            has_positive_interaction = True

        indices.append(
            RECIPE_INDEX[recipe_id]
        )

        weights.append(weight)

    if not indices or not has_positive_interaction:
        return None

    recipe_vectors = tfidf_matrix[indices]

    weights = np.asarray(
        weights,
        dtype=float
    )

    weighted_vectors = recipe_vectors.multiply(
        weights.reshape(-1, 1)
    )

    user_profile = np.asarray(
        weighted_vectors.sum(axis=0)
    )

    total_weight = np.abs(weights).sum()

    user_profile = user_profile / total_weight

    if np.linalg.norm(user_profile) == 0:
        return None

    return user_profile


# =========================================
# PERSONALIZED RECOMMENDATIONS
# =========================================

def recommend_personalized_recipes(
    user_id,
    top_n=10,
    max_time=None
):

    recipe_weights, interacted_recipes = (
        get_user_interactions(user_id)
    )

    user_profile = build_user_profile(
        recipe_weights
    )

    if user_profile is None:
        return []

    similarities = cosine_similarity(
        user_profile,
        tfidf_matrix
    ).flatten()

    sorted_indices = similarities.argsort()[::-1]

    recommendations = []

    for index in sorted_indices:

        similarity = float(
            similarities[index]
        )

        if similarity <= 0:
            continue

        recipe_id = int(
            df.iloc[index]["ID"]
        )

        if recipe_id in interacted_recipes:
            continue

        if not matches_time(recipe_id, max_time):
            continue

        recipe = get_recipe_by_id(recipe_id)

        if recipe is None:
            continue

        recipe["score"] = round(
            similarity * 100,
            2
        )

        recipe["recommendation_type"] = (
            "Personalized Content-Based"
        )

        recommendations.append(recipe)

        if len(recommendations) >= top_n:
            break

    return recommendations