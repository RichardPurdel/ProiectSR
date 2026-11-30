import numpy as np
import pandas as pd

from sklearn.metrics.pairwise import cosine_similarity

from ratings import get_all_ratings

from recommender import (
    get_recipe_by_id,
    matches_time
)


# =========================================
# USER-ITEM MATRIX
# =========================================

def build_user_item_matrix():

    ratings = get_all_ratings()

    if not ratings:
        return pd.DataFrame()

    ratings_df = pd.DataFrame(ratings)

    user_item_matrix = ratings_df.pivot_table(

        index="user_id",

        columns="recipe_id",

        values="rating",

        aggfunc="mean"

    )

    return user_item_matrix


# =========================================
# FIND SIMILAR USERS
# =========================================

def find_similar_users(
    user_id,
    user_item_matrix,
    min_common=2
):

    user_id = int(user_id)

    if user_id not in user_item_matrix.index:
        return []

    target_ratings = user_item_matrix.loc[user_id]

    similarities = []

    for other_user_id in user_item_matrix.index:

        if other_user_id == user_id:
            continue

        other_ratings = user_item_matrix.loc[
            other_user_id
        ]

        common_mask = (
            target_ratings.notna()
            & other_ratings.notna()
        )

        common_count = int(common_mask.sum())

        if common_count < min_common:
            continue

        target_vector = (
            target_ratings[common_mask]
            .to_numpy(dtype=float)
            .reshape(1, -1)
        )

        other_vector = (
            other_ratings[common_mask]
            .to_numpy(dtype=float)
            .reshape(1, -1)
        )

        similarity = cosine_similarity(
            target_vector,
            other_vector
        )[0][0]

        similarity *= (
            common_count / (common_count + 2)
        )

        if similarity > 0:

            similarities.append((
                other_user_id,
                float(similarity)
            ))

    similarities.sort(
        key=lambda item: item[1],
        reverse=True
    )

    return similarities


# =========================================
# KNN RATING PREDICTIONS
# =========================================

def get_knn_scores(
    user_id,
    k=5,
    min_common=2
):

    user_id = int(user_id)

    matrix = build_user_item_matrix()

    if matrix.empty:
        return {}

    if user_id not in matrix.index:
        return {}

    similar_users = find_similar_users(

        user_id,

        matrix,

        min_common=min_common

    )

    if not similar_users:
        return {}

    user_ratings = matrix.loc[user_id]

    user_mean = user_ratings.mean()

    unrated_recipes = user_ratings[
        user_ratings.isna()
    ].index

    predictions = {}

    for recipe_id in unrated_recipes:

        weighted_sum = 0.0

        similarity_sum = 0.0

        neighbor_count = 0

        for neighbor_id, similarity in similar_users:

            neighbor_rating = matrix.loc[
                neighbor_id,
                recipe_id
            ]

            if pd.isna(neighbor_rating):
                continue

            neighbor_mean = matrix.loc[
                neighbor_id
            ].mean()

            weighted_sum += similarity * (
                neighbor_rating - neighbor_mean
            )

            similarity_sum += abs(similarity)

            neighbor_count += 1

            if neighbor_count >= k:
                break

        if similarity_sum > 0:

            predicted_rating = (
                user_mean
                + weighted_sum / similarity_sum
            )

            predictions[int(recipe_id)] = float(

                np.clip(
                    predicted_rating,
                    1,
                    5
                )

            )

    return predictions


# =========================================
# KNN RECOMMENDATIONS
# =========================================

def recommend_knn_recipes(
    user_id,
    top_n=10,
    k=5,
    min_common=2,
    max_time=None
):

    predictions = get_knn_scores(

        user_id,

        k=k,

        min_common=min_common

    )

    sorted_predictions = sorted(
        predictions.items(),
        key=lambda item: item[1],
        reverse=True
    )

    recommendations = []

    for recipe_id, prediction in sorted_predictions:

        if not matches_time(recipe_id, max_time):
            continue

        recipe = get_recipe_by_id(recipe_id)

        if recipe is None:
            continue

        recipe["score"] = round(
            prediction,
            2
        )

        recipe["recommendation_type"] = (
            "Collaborative Filtering - KNN"
        )

        recommendations.append(recipe)

        if len(recommendations) >= top_n:
            break

    return recommendations