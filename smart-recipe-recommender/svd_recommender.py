# import numpy as np
# import pandas as pd

# from collaborative_recommender import (
#     build_user_item_matrix
# )

# from recommender import (
#     get_recipe_by_id,
#     matches_time
# )


# # =========================================
# # SVD MATRIX FACTORIZATION
# # =========================================

# def build_svd_model(n_factors=10):

#     matrix = build_user_item_matrix()

#     if matrix.empty:
#         return None

#     number_of_users = matrix.shape[0]

#     number_of_recipes = matrix.shape[1]

#     if number_of_users < 2:
#         return None

#     if number_of_recipes < 2:
#         return None

#     user_means = matrix.mean(axis=1)

#     centered_matrix = matrix.sub(
#         user_means,
#         axis=0
#     )

#     filled_matrix = centered_matrix.fillna(0)

#     values = filled_matrix.to_numpy(
#         dtype=float
#     )

#     if np.linalg.norm(values) == 0:
#         return None

#     U, singular_values, Vt = np.linalg.svd(

#         values,

#         full_matrices=False

#     )

#     k = min(

#         n_factors,

#         len(singular_values) - 1

#     )

#     if k < 1:
#         return None

#     U_k = U[:, :k]

#     sigma_k = np.diag(
#         singular_values[:k]
#     )

#     Vt_k = Vt[:k, :]

#     reconstructed_matrix = (
#         U_k @ sigma_k @ Vt_k
#     )

#     predicted_ratings = (
#         reconstructed_matrix
#         + user_means.to_numpy().reshape(-1, 1)
#     )

#     predicted_ratings = np.clip(
#         predicted_ratings,
#         1,
#         5
#     )

#     predictions_df = pd.DataFrame(

#         predicted_ratings,

#         index=matrix.index,

#         columns=matrix.columns

#     )

#     return {

#         "original_matrix": matrix,

#         "predicted_matrix": predictions_df,

#         "n_factors": k

#     }


# # =========================================
# # SVD RATING PREDICTIONS
# # =========================================

# def get_svd_scores(
#     user_id,
#     n_factors=10
# ):

#     user_id = int(user_id)

#     model = build_svd_model(
#         n_factors=n_factors
#     )

#     if model is None:
#         return {}

#     original_matrix = model[
#         "original_matrix"
#     ]

#     predicted_matrix = model[
#         "predicted_matrix"
#     ]

#     if user_id not in original_matrix.index:
#         return {}

#     user_ratings = original_matrix.loc[
#         user_id
#     ]

#     if user_ratings.notna().sum() < 2:
#         return {}

#     unrated_recipes = user_ratings[
#         user_ratings.isna()
#     ].index

#     predictions = {}

#     for recipe_id in unrated_recipes:

#         predicted_rating = predicted_matrix.loc[
#             user_id,
#             recipe_id
#         ]

#         predictions[int(recipe_id)] = float(
#             predicted_rating
#         )

#     return predictions


# # =========================================
# # SVD RECOMMENDATIONS
# # =========================================

# def recommend_svd_recipes(
#     user_id,
#     top_n=10,
#     n_factors=10,
#     max_time=None
# ):

#     predictions = get_svd_scores(

#         user_id,

#         n_factors=n_factors

#     )

#     sorted_predictions = sorted(
#         predictions.items(),
#         key=lambda item: item[1],
#         reverse=True
#     )

#     recommendations = []

#     for recipe_id, prediction in sorted_predictions:

#         if not matches_time(recipe_id, max_time):
#             continue

#         recipe = get_recipe_by_id(recipe_id)

#         if recipe is None:
#             continue

#         recipe["score"] = round(
#             prediction,
#             2
#         )

#         recipe["recommendation_type"] = (
#             "Collaborative Filtering - SVD"
#         )

#         recommendations.append(recipe)

#         if len(recommendations) >= top_n:
#             break

#     return recommendations
import numpy as np
import pandas as pd

from collaborative_recommender import (
    build_user_item_matrix
)

from recommender import (
    get_recipe_by_id,
    matches_time
)


# =========================================
# SVD MATRIX FACTORIZATION
# =========================================

def build_svd_model(n_factors=10):

    matrix = build_user_item_matrix()

    if matrix.empty:
        return None

    number_of_users = matrix.shape[0]

    number_of_recipes = matrix.shape[1]

    if number_of_users < 2:
        return None

    if number_of_recipes < 2:
        return None

    user_means = matrix.mean(axis=1)

    centered_matrix = matrix.sub(
        user_means,
        axis=0
    )

    filled_matrix = centered_matrix.fillna(0)

    values = filled_matrix.to_numpy(
        dtype=float
    )

    if np.linalg.norm(values) == 0:
        return None

    U, singular_values, Vt = np.linalg.svd(

        values,

        full_matrices=False

    )

    k = min(

        n_factors,

        max(1, len(singular_values) - 2)

    )

    if k < 1:
        return None

    U_k = U[:, :k]

    sigma_k = np.diag(
        singular_values[:k]
    )

    Vt_k = Vt[:k, :]

    reconstructed_matrix = (
        U_k @ sigma_k @ Vt_k
    )

    predicted_ratings = (
        reconstructed_matrix
        + user_means.to_numpy().reshape(-1, 1)
    )

    predicted_ratings = np.clip(
        predicted_ratings,
        1,
        5
    )

    predictions_df = pd.DataFrame(

        predicted_ratings,

        index=matrix.index,

        columns=matrix.columns

    )

    return {

        "original_matrix": matrix,

        "predicted_matrix": predictions_df,

        "n_factors": k

    }


# =========================================
# SVD RATING PREDICTIONS
# =========================================

def get_svd_scores(
    user_id,
    n_factors=10
):

    user_id = int(user_id)

    model = build_svd_model(
        n_factors=n_factors
    )

    if model is None:
        return {}

    original_matrix = model[
        "original_matrix"
    ]

    predicted_matrix = model[
        "predicted_matrix"
    ]

    if user_id not in original_matrix.index:
        return {}

    user_ratings = original_matrix.loc[
        user_id
    ]

    if user_ratings.notna().sum() < 2:
        return {}

    unrated_recipes = user_ratings[
        user_ratings.isna()
    ].index

    predictions = {}

    for recipe_id in unrated_recipes:

        predicted_rating = predicted_matrix.loc[
            user_id,
            recipe_id
        ]

        predictions[int(recipe_id)] = float(
            predicted_rating
        )

    return predictions


# =========================================
# SVD RECOMMENDATIONS
# =========================================

def recommend_svd_recipes(
    user_id,
    top_n=10,
    n_factors=10,
    max_time=None
):

    predictions = get_svd_scores(

        user_id,

        n_factors=n_factors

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
            "Collaborative Filtering - SVD"
        )

        recommendations.append(recipe)

        if len(recommendations) >= top_n:
            break

    return recommendations