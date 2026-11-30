from recommender import (
    df,
    get_recipe_by_id,
    matches_time
)

from personalized_recommender import (
    recommend_personalized_recipes,
    get_user_interactions
)

from popularity_recommender import (
    get_popularity_scores
)

from collaborative_recommender import (
    get_knn_scores
)

from svd_recommender import (
    get_svd_scores
)


# =========================================
# HYBRID WEIGHTS
# =========================================

WEIGHTS = {

    "content": 0.40,

    "knn": 0.25,

    "svd": 0.25,

    "popularity": 0.10

}


# =========================================
# NORMALIZE RATING SCORES
# =========================================

def normalize_rating(score):

    return max(
        0.0,
        min(1.0, (score - 1) / 4)
    )


# =========================================
# RANDOM FALLBACK
# =========================================

def recommend_random_recipes(
    top_n=10,
    excluded_ids=None,
    max_time=None
):

    excluded_ids = set(
        excluded_ids or []
    )

    available_recipes = df[

        ~df["ID"].isin(excluded_ids)

        & df["ID"].map(
            lambda rid: matches_time(
                rid,
                max_time
            )
        )

    ]

    if available_recipes.empty:
        return []

    sample = available_recipes.sample(

        n=min(
            top_n,
            len(available_recipes)
        )

    )

    recommendations = []

    for recipe_id in sample["ID"]:

        recipe = get_recipe_by_id(
            int(recipe_id)
        )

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
# HYBRID RECOMMENDATIONS
# =========================================

def recommend_hybrid_recipes(
    user_id,
    top_n=10,
    max_time=None
):

    _, interacted_recipes = (
        get_user_interactions(user_id)
    )

    # Content-Based scores

    content_recipes = (
        recommend_personalized_recipes(

            user_id,

            top_n=100,

            max_time=max_time

        )
    )

    content_scores = {

        recipe["id"]: recipe["score"] / 100

        for recipe in content_recipes

    }

    # KNN scores

    knn_scores = {

        recipe_id: normalize_rating(score)

        for recipe_id, score in
        get_knn_scores(user_id).items()

    }

    # SVD scores

    svd_scores = {

        recipe_id: normalize_rating(score)

        for recipe_id, score in
        get_svd_scores(user_id).items()

    }

    # Popularity scores

    popularity_scores = {

        recipe_id: normalize_rating(score)

        for recipe_id, score in
        get_popularity_scores(
            excluded_ids=interacted_recipes
        ).items()

    }

    algorithms = {

        "content": content_scores,

        "knn": knn_scores,

        "svd": svd_scores,

        "popularity": popularity_scores

    }

    # Keep only available algorithms

    active_algorithms = {

        name: {

            recipe_id: score

            for recipe_id, score in scores.items()

            if recipe_id not in interacted_recipes

            and matches_time(recipe_id, max_time)

        }

        for name, scores in algorithms.items()

        if scores

    }

    active_algorithms = {

        name: scores

        for name, scores in active_algorithms.items()

        if scores

    }

    # Cold Start: no available scores

    if not active_algorithms:

        return recommend_random_recipes(

            top_n=top_n,

            max_time=max_time,

            excluded_ids=interacted_recipes

        )

    # Redistribute weights among available methods

    total_weight = sum(

        WEIGHTS[name]

        for name in active_algorithms

    )

    normalized_weights = {

        name: WEIGHTS[name] / total_weight

        for name in active_algorithms

    }

    hybrid_scores = {}

    recipe_sources = {}

    for algorithm_name, scores in active_algorithms.items():

        weight = normalized_weights[
            algorithm_name
        ]

        for recipe_id, score in scores.items():

            hybrid_scores[recipe_id] = (

                hybrid_scores.get(recipe_id, 0.0)

                + weight * score

            )

            recipe_sources.setdefault(
                recipe_id,
                []
            ).append(algorithm_name)

    sorted_recipes = sorted(

        hybrid_scores.items(),

        key=lambda item: item[1],

        reverse=True

    )

    recommendations = []

    algorithm_labels = {

        "content": "Content-Based",

        "knn": "KNN",

        "svd": "SVD",

        "popularity": "Popularity-Based"

    }

    for recipe_id, score in sorted_recipes:

        recipe = get_recipe_by_id(recipe_id)

        if recipe is None:
            continue

        sources = recipe_sources[
            recipe_id
        ]

        recipe["score"] = round(
            score * 100,
            2
        )

        recipe["recommendation_type"] = (
            "Hybrid Filtering"
        )

        recipe["sources"] = [

            algorithm_labels[source]

            for source in sources

        ]

        recipe["reason"] = (
            "Recommended using "
            + ", ".join(recipe["sources"])
            + "."
        )

        if set(active_algorithms) == {"popularity"}:

            recipe["recommendation_type"] = (
                "Cold Start - Popularity"
            )

        elif len(active_algorithms) == 1:

            recipe["recommendation_type"] = (
                algorithm_labels[
                    next(iter(active_algorithms))
                ]
            )

        recommendations.append(recipe)

        if len(recommendations) >= top_n:
            break

    # Complete the list when necessary

    remaining = top_n - len(recommendations)

    if remaining > 0:

        excluded = interacted_recipes | {

            recipe["id"]

            for recipe in recommendations

        }

        recommendations.extend(

            recommend_random_recipes(

                top_n=remaining,

                max_time=max_time,

                excluded_ids=excluded

            )

        )

    return recommendations