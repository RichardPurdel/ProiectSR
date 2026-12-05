from recommender import (
    df,
    get_recipe_by_id,
    matches_time
)

from personalized_recommender import (
    recommend_personalized_recipes,
    get_user_interactions
)

from popularity_recommender import get_popularity_scores
from collaborative_recommender import get_knn_scores
from svd_recommender import get_svd_scores

from preferences import get_user_preferences

from preference_recommender import (
    has_active_preferences,
    recommend_preference_recipes,
    matches_diet,
    matches_excluded_ingredients,
    get_effective_max_time
)


# =========================================
# HYBRID ALGORITHM WEIGHTS
# =========================================

WEIGHTS = {
    "preference": 0.25,
    "content": 0.30,
    "knn": 0.20,
    "svd": 0.15,
    "popularity": 0.10
}


ALGORITHM_LABELS = {
    "preference": "Preference-Based",
    "content": "Content-Based",
    "knn": "KNN",
    "svd": "SVD",
    "popularity": "Popularity-Based"
}


# =========================================
# NORMALIZE RATING SCORES
# =========================================

def normalize_rating(score):

    return max(
        0.0,
        min(1.0, (float(score) - 1) / 4)
    )


def normalize_percentage(score):

    return max(
        0.0,
        min(1.0, float(score) / 100)
    )


# =========================================
# RANDOM DISCOVERY
# =========================================

def recommend_random_recipes(
    top_n=10,
    excluded_ids=None,
    max_time=None
):

    excluded_ids = set(excluded_ids or [])

    if top_n <= 0:
        return []

    available_recipes = df[
        ~df["ID"].isin(excluded_ids)
        & df["ID"].map(
            lambda rid: matches_time(rid, max_time)
        )
    ]

    if available_recipes.empty:
        return []

    sample = available_recipes.sample(
        n=min(top_n, len(available_recipes))
    )

    recommendations = []

    for recipe_id in sample["ID"]:

        recipe = get_recipe_by_id(int(recipe_id))

        if recipe is None:
            continue

        recipe["score"] = None

        recipe["recommendation_type"] = (
            "Cold Start - Discovery"
        )

        recipe["reason"] = (
            "Explore new recipes to discover "
            "your personal taste."
        )

        recommendations.append(recipe)

    return recommendations


# =========================================
# COMPATIBLE RECIPE IDS
# =========================================

def get_compatible_recipe_ids(
    preferences,
    active_preferences,
    excluded_ids,
    max_time
):

    compatible_ids = set()

    for _, row in df.iterrows():

        recipe_id = int(row["ID"])

        if recipe_id in excluded_ids:
            continue

        if not matches_time(recipe_id, max_time):
            continue

        if active_preferences:

            ingredients = str(
                row["Cleaned_Ingredients"]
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

        compatible_ids.add(recipe_id)

    return compatible_ids


# =========================================
# FILTER ALGORITHM SCORES
# =========================================

def filter_algorithm_scores(
    scores,
    compatible_ids
):

    return {

        int(recipe_id): float(score)

        for recipe_id, score in scores.items()

        if int(recipe_id) in compatible_ids

    }


# =========================================
# HYBRID RECOMMENDATION
# =========================================

def recommend_hybrid_recipes(
    user_id,
    top_n=10,
    max_time=None
):

    if top_n <= 0:
        return []

    # =====================================
    # USER INTERACTIONS
    # =====================================

    _, interacted_recipes = get_user_interactions(
        user_id
    )

    interacted_recipes = set(
        interacted_recipes
    )

    # Hybrid is not used for a completely
    # new user without interactions.

    if not interacted_recipes:
        return []

    # =====================================
    # USER PREFERENCES
    # =====================================

    preferences = get_user_preferences(
        user_id
    )

    active_preferences = has_active_preferences(
        user_id
    )

    effective_max_time = max_time

    if active_preferences:

        effective_max_time = get_effective_max_time(

            preferences["max_time"],

            max_time

        )

    # =====================================
    # HARD FILTERS
    # =====================================

    compatible_ids = get_compatible_recipe_ids(

        preferences=preferences,

        active_preferences=active_preferences,

        excluded_ids=interacted_recipes,

        max_time=effective_max_time

    )

    if not compatible_ids:
        return []

    # =====================================
    # PREFERENCE-BASED SCORES
    # =====================================

    preference_scores = {}

    if active_preferences:

        preference_recipes = (
            recommend_preference_recipes(

                user_id=user_id,

                top_n=len(df),

                max_time=effective_max_time,

                excluded_ids=interacted_recipes

            )
        )

        preference_scores = {

            recipe["id"]: normalize_percentage(
                recipe["score"]
            )

            for recipe in preference_recipes

        }

    # =====================================
    # CONTENT-BASED SCORES
    # =====================================

    content_recipes = (
        recommend_personalized_recipes(

            user_id,

            top_n=len(df),

            max_time=effective_max_time

        )
    )

    content_scores = {

        recipe["id"]: normalize_percentage(
            recipe["score"]
        )

        for recipe in content_recipes

    }

    # =====================================
    # KNN SCORES
    # =====================================

    knn_scores = {

        recipe_id: normalize_rating(score)

        for recipe_id, score in
        get_knn_scores(user_id).items()

    }

    # =====================================
    # SVD SCORES
    # =====================================

    svd_scores = {

        recipe_id: normalize_rating(score)

        for recipe_id, score in
        get_svd_scores(user_id).items()

    }

    # =====================================
    # POPULARITY-BASED SCORES
    # =====================================

    popularity_scores = {

        recipe_id: normalize_rating(score)

        for recipe_id, score in
        get_popularity_scores(

            excluded_ids=interacted_recipes

        ).items()

    }

    # =====================================
    # COLLECT ALGORITHM SCORES
    # =====================================

    algorithms = {

        "preference": preference_scores,

        "content": content_scores,

        "knn": knn_scores,

        "svd": svd_scores,

        "popularity": popularity_scores

    }

    active_algorithms = {}

    for name, scores in algorithms.items():

        filtered_scores = filter_algorithm_scores(

            scores,

            compatible_ids

        )

        if filtered_scores:

            active_algorithms[name] = (
                filtered_scores
            )

    # =====================================
    # CHECK HYBRID AVAILABILITY
    # =====================================

    # Hybrid must combine at least two
    # recommendation algorithms.

    if len(active_algorithms) < 2:
        return []

    # At least one personalized method
    # must be available.

    personalized_methods = {

        "content",

        "knn",

        "svd"

    }

    if not personalized_methods.intersection(
        active_algorithms
    ):
        return []

    # =====================================
    # NORMALIZE ACTIVE WEIGHTS
    # =====================================

    total_weight = sum(

        WEIGHTS[name]

        for name in active_algorithms

    )

    normalized_weights = {

        name: WEIGHTS[name] / total_weight

        for name in active_algorithms

    }

    # =====================================
    # CALCULATE HYBRID SCORES
    # =====================================

    hybrid_scores = {}

    recipe_sources = {}

    recipe_score_details = {}

    for algorithm_name, scores in (
        active_algorithms.items()
    ):

        weight = normalized_weights[
            algorithm_name
        ]

        for recipe_id, score in scores.items():

            contribution = weight * score

            hybrid_scores[recipe_id] = (

                hybrid_scores.get(
                    recipe_id,
                    0.0
                )

                + contribution

            )

            recipe_sources.setdefault(
                recipe_id,
                []
            ).append(algorithm_name)

            recipe_score_details.setdefault(
                recipe_id,
                {}
            )[algorithm_name] = {

                "algorithm": ALGORITHM_LABELS[
                    algorithm_name
                ],

                "score": round(
                    score * 100,
                    2
                ),

                "weight": round(
                    weight * 100,
                    2
                ),

                "contribution": round(
                    contribution * 100,
                    2
                )

            }

    # =====================================
    # SORT RECIPES
    # =====================================

    sorted_recipes = sorted(

        hybrid_scores.items(),

        key=lambda item: (

            -item[1],

            item[0]

        )

    )

    # =====================================
    # BUILD FINAL RECOMMENDATIONS
    # =====================================

    recommendations = []

    for recipe_id, score in sorted_recipes:

        if score <= 0:
            continue

        recipe = get_recipe_by_id(
            recipe_id
        )

        if recipe is None:
            continue

        sources = recipe_sources[
            recipe_id
        ]

        # Only count algorithms that made
        # a positive contribution.

        contributing_sources = [

            source

            for source in sources

            if active_algorithms[source][recipe_id] > 0

        ]

        # A Hybrid recommendation must have
        # contributions from at least two methods.

        if len(contributing_sources) < 2:
            continue

        recipe["score"] = round(

            score * 100,

            2

        )

        recipe["recommendation_type"] = (
            "Hybrid Filtering"
        )

        recipe["sources"] = [

            ALGORITHM_LABELS[source]

            for source in contributing_sources

        ]

        recipe["active_algorithms"] = [

            ALGORITHM_LABELS[name]

            for name in active_algorithms

        ]

        recipe["algorithm_weights"] = {

            ALGORITHM_LABELS[name]: round(
                weight * 100,
                2
            )

            for name, weight in
            normalized_weights.items()

        }

        # Include every active algorithm.
        # Missing predictions contribute zero.

        recipe["score_details"] = [

            recipe_score_details[recipe_id].get(

                name,

                {

                    "algorithm": ALGORITHM_LABELS[name],

                    "score": None,

                    "weight": round(
                        normalized_weights[name] * 100,
                        2
                    ),

                    "contribution": 0.0

                }

            )

            for name in active_algorithms

        ]

        recipe["reason"] = (

            "Recommended using "

            + ", ".join(recipe["sources"])

            + "."

        )

        recommendations.append(recipe)

        if len(recommendations) >= top_n:
            break

    return recommendations