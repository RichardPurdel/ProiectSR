import re

import numpy as np

from sklearn.metrics.pairwise import cosine_similarity

from preferences import get_user_preferences

from recommender import (
    df,
    vectorizer,
    tfidf_matrix,
    prepare_ingredient_document,
    get_recipe_by_id,
    matches_time
)


# =========================================
# DIETARY CLASSIFICATION
# =========================================

MEAT = (
    "chicken", "beef", "pork", "lamb",
    "turkey", "duck", "bacon", "ham",
    "sausage", "veal", "venison",
    "salami", "pepperoni", "gelatin",
    "lard", "meat", "prosciutto",
    "pancetta", "chorizo", "mutton",
    "chicken broth", "beef broth",
    "chicken stock", "beef stock"
)

SEAFOOD = (
    "fish", "salmon", "tuna", "shrimp",
    "crab", "lobster", "cod", "trout",
    "anchovy", "anchovies", "sardines",
    "mussels", "clams", "oyster",
    "scallops", "squid", "octopus",
    "halibut", "tilapia", "mackerel",
    "fish sauce", "prawns", "herring",
    "sea bass", "oyster sauce"
)

DAIRY = (
    "milk", "butter", "cheese", "cream",
    "yogurt", "yoghurt", "mozzarella",
    "parmesan", "cheddar", "ricotta",
    "mascarpone", "whey", "ghee",
    "feta", "buttermilk", "sour cream",
    "cream cheese", "condensed milk"
)

ANIMAL_PRODUCTS = (
    "egg", "eggs", "honey", "mayonnaise"
)


# =========================================
# CUISINE CLASSIFICATION
# =========================================

CUISINE_KEYWORDS = {

    "Italian": (
        "italian",
        "pasta",
        "risotto",
        "pizza",
        "lasagna",
        "lasagne",
        "gnocchi",
        "bruschetta",
        "pesto",
        "tiramisu",
        "spaghetti",
        "ravioli",
        "fettuccine",
        "linguine",
        "carbonara",
        "bolognese",
        "focaccia",
        "caprese",
        "minestrone",
        "panna cotta"
    ),

    "Romanian": (
        "romanian",
        "sarmale",
        "mamaliga",
        "mămăligă",
        "mici",
        "mititei",
        "ciorba",
        "ciorbă",
        "cozonac",
        "papanasi",
        "papanași",
        "zacusca",
        "zacuscă",
        "polenta",
        "cabbage rolls",
        "stuffed cabbage",
        "stuffed peppers",
        "stuffed bell peppers",
        "sour soup",
        "tripe soup",
        "bean soup",
        "meatball soup",
        "pork stew",
        "eggplant spread",
        "eggplant salad",
        "sweet cheese dumplings",
        "sweet walnut bread",
        "stuffed vine leaves",
        "stuffed grape leaves",
        "sour cabbage",
        "sauerkraut rolls",
        "plum dumplings",
        "cheese dumplings",
        "white bean spread"
    ),

    "French": (
        "french",
        "quiche",
        "ratatouille",
        "croissant",
        "souffle",
        "soufflé",
        "crepe",
        "crêpe",
        "gratin",
        "bouillabaisse",
        "coq au vin",
        "beef bourguignon",
        "creme brulee",
        "crème brûlée",
        "madeleine",
        "brioche",
        "baguette",
        "tarte tatin",
        "french onion soup"
    ),

    "Asian": (
        "asian",
        "chinese",
        "japanese",
        "korean",
        "thai",
        "vietnamese",
        "soy sauce",
        "miso",
        "tofu",
        "sushi",
        "ramen",
        "teriyaki",
        "wok",
        "kimchi",
        "fried rice",
        "stir fry",
        "stir-fry",
        "rice noodles",
        "spring rolls",
        "pad thai",
        "tempura",
        "udon",
        "soba",
        "bok choy",
        "hoisin sauce",
        "sesame oil"
    ),

    "Mexican": (
        "mexican",
        "taco",
        "tortilla",
        "burrito",
        "enchilada",
        "quesadilla",
        "guacamole",
        "salsa",
        "chipotle",
        "nachos",
        "fajita",
        "tamale",
        "chilaquiles",
        "tostada",
        "poblano",
        "jalapeno",
        "jalapeño"
    ),

    "Mediterranean": (
        "mediterranean",
        "greek",
        "hummus",
        "tzatziki",
        "falafel",
        "couscous",
        "tabbouleh",
        "feta",
        "tahini",
        "moussaka",
        "souvlaki",
        "baba ganoush",
        "shakshuka",
        "greek salad",
        "kalamata olives",
        "pita bread"
    ),

    "Indian": (
        "indian",
        "curry",
        "garam masala",
        "tandoori",
        "biryani",
        "naan",
        "tikka",
        "chutney",
        "samosa",
        "paneer",
        "dal",
        "dhal",
        "vindaloo",
        "korma",
        "masala",
        "chapati",
        "raita"
    ),

    "American": (
        "american",
        "burger",
        "barbecue",
        "brownie",
        "pancake",
        "cornbread",
        "mac and cheese",
        "hot dog",
        "buffalo wings",
        "cheeseburger",
        "fried chicken",
        "apple pie",
        "pumpkin pie",
        "meatloaf",
        "coleslaw",
        "pulled pork",
        "chocolate chip cookies",
        "sloppy joe"
    )
}


# =========================================
# TEXT MATCHING
# =========================================

def contains_keyword(text, keyword):

    keyword = keyword.strip().lower()

    if not keyword:
        return False

    pattern = (
        r"\b"
        + re.escape(keyword)
        + r"(?:s|es)?\b"
    )

    return bool(
        re.search(pattern, text.lower())
    )


def contains_any(text, keywords):

    return any(
        contains_keyword(text, keyword)
        for keyword in keywords
    )


# =========================================
# CHECK DIETARY PREFERENCE
# =========================================

def matches_diet(ingredients, diet):

    if diet == "No preference":

        return True

    if diet == "Vegetarian":

        forbidden = MEAT + SEAFOOD

    elif diet == "Vegan":

        forbidden = (
            MEAT
            + SEAFOOD
            + DAIRY
            + ANIMAL_PRODUCTS
        )

    elif diet == "Pescatarian":

        forbidden = MEAT

    elif diet == "Lactose-free":

        forbidden = DAIRY

    else:

        return False

    return not contains_any(
        ingredients,
        forbidden
    )


# =========================================
# CHECK EXCLUDED INGREDIENTS
# =========================================

def matches_excluded_ingredients(
    ingredients,
    excluded_ingredients
):

    return not contains_any(
        ingredients,
        excluded_ingredients
    )


# =========================================
# CUISINE SCORE
# =========================================

def calculate_cuisine_score(
    recipe_text,
    preferred_cuisines
):

    if not preferred_cuisines:
        return None

    scores = []

    for cuisine in preferred_cuisines:

        keywords = CUISINE_KEYWORDS.get(
            cuisine,
            ()
        )

        matches = sum(

            contains_keyword(
                recipe_text,
                keyword
            )

            for keyword in keywords

        )

        if matches == 0:

            score = 0.0

        elif matches == 1:

            score = 0.7

        elif matches == 2:

            score = 0.9

        else:

            score = 1.0

        scores.append(score)

    return max(scores, default=0.0)


# =========================================
# ESTIMATE RECIPE DIFFICULTY
# =========================================

def estimate_difficulty(
    ingredient_count,
    instructions
):

    word_count = len(
        instructions.split()
    )

    if (
        ingredient_count <= 8
        and word_count <= 150
    ):

        return "Beginner"

    if (
        ingredient_count <= 15
        and word_count <= 350
    ):

        return "Intermediate"

    return "Advanced"


# =========================================
# EXPERIENCE SCORE
# =========================================

def calculate_experience_score(
    recipe_difficulty,
    preferred_experience
):

    if preferred_experience == "No preference":
        return None

    levels = {

        "Beginner": 1,

        "Intermediate": 2,

        "Advanced": 3

    }

    recipe_level = levels[
        recipe_difficulty
    ]

    user_level = levels[
        preferred_experience
    ]

    difference = abs(
        recipe_level - user_level
    )

    return 1.0 - difference / 2


# =========================================
# INGREDIENT SIMILARITY
# =========================================

def calculate_ingredient_scores(
    preferred_ingredients
):

    if not preferred_ingredients:
        return None

    # Aplicarea aceleiasi preprocesari
    # utilizate pentru dataset si cautare

    user_text = prepare_ingredient_document(
        preferred_ingredients
    )

    # Transformarea preferintelor intr-un vector TF-IDF

    user_vector = vectorizer.transform(
        [user_text]
    )

    # Calcularea similaritatii cosinus

    scores = cosine_similarity(
        user_vector,
        tfidf_matrix
    ).flatten()

    return scores


# =========================================
# CHECK IF USER HAS ACTIVE PREFERENCES
# =========================================

def has_active_preferences(user_id):

    preferences = get_user_preferences(
        user_id
    )

    if preferences["onboarding_status"] != "completed":

        return False

    return bool(

        preferences["diet"] != "No preference"

        or preferences["cuisines"]

        or preferences["preferred_ingredients"]

        or preferences["excluded_ingredients"]

        or preferences["experience"] != "No preference"

        or preferences["max_time"] != "any"

    )


# =========================================
# COMBINE TIME FILTERS
# =========================================

def get_effective_max_time(
    preferred_time,
    selected_time
):

    limits = []

    if preferred_time != "any":

        limits.append(
            int(preferred_time)
        )

    if selected_time is not None:

        limits.append(
            int(selected_time)
        )

    return min(limits) if limits else None


# =========================================
# PREFERENCE-BASED RECOMMENDER
# =========================================

def recommend_preference_recipes(
    user_id,
    top_n=10,
    max_time=None,
    excluded_ids=None
):

    preferences = get_user_preferences(
        user_id
    )

    if not has_active_preferences(user_id):

        return []

    excluded_ids = set(
        excluded_ids or []
    )

    effective_max_time = get_effective_max_time(

        preferences["max_time"],

        max_time

    )

    ingredient_scores = calculate_ingredient_scores(
        preferences["preferred_ingredients"]
    )

    candidates = []

    for position, (_, row) in enumerate(
        df.iterrows()
    ):

        recipe_id = int(row["ID"])

        if recipe_id in excluded_ids:

            continue

        # =================================
        # TIME FILTER
        # =================================

        if not matches_time(

            recipe_id,

            effective_max_time

        ):

            continue

        ingredients = str(
            row["Cleaned_Ingredients"]
        ).lower()

        title = str(
            row["Title"]
        ).lower()

        instructions = str(
            row["Instructions"]
        )

        recipe_text = (
            title + " " + ingredients
        )

        # =================================
        # DIET FILTER
        # =================================

        if not matches_diet(

            ingredients,

            preferences["diet"]

        ):

            continue

        # =================================
        # EXCLUDED INGREDIENTS FILTER
        # =================================

        if not matches_excluded_ingredients(

            ingredients,

            preferences["excluded_ingredients"]

        ):

            continue

        # =================================
        # ESTIMATE DIFFICULTY
        # =================================

        ingredient_data = row[
            "Cleaned_Ingredients"
        ]

        if isinstance(

            ingredient_data,

            (list, tuple, np.ndarray)

        ):

            ingredient_count = len(
                ingredient_data
            )

        else:

            ingredient_count = len(
                str(ingredient_data).split(",")
            )

        difficulty = estimate_difficulty(

            ingredient_count,

            instructions

        )

        # =================================
        # INDIVIDUAL SCORES
        # =================================

        weighted_scores = []

        # Ingredient similarity - 50%

        if ingredient_scores is not None:

            weighted_scores.append((

                float(ingredient_scores[position]),

                0.50

            ))

        # Cuisine matching - 30%

        cuisine_score = calculate_cuisine_score(

            recipe_text,

            preferences["cuisines"]

        )

        if cuisine_score is not None:

            weighted_scores.append((

                cuisine_score,

                0.30

            ))

        # Cooking experience - 20%

        experience_score = calculate_experience_score(

            difficulty,

            preferences["experience"]

        )

        if experience_score is not None:

            weighted_scores.append((

                experience_score,

                0.20

            ))

        # =================================
        # FINAL SCORE
        # =================================

        if weighted_scores:

            total_weight = sum(

                weight

                for _, weight in weighted_scores

            )

            final_score = sum(

                score * weight

                for score, weight in weighted_scores

            ) / total_weight

            # Avoid recommending recipes that
            # match none of the ranking criteria.

            if final_score <= 0:

                continue

        else:

            # Recipe matches the selected filters.
            # No additional ranking preference.

            final_score = 1.0

        candidates.append({

            "recipe_id": recipe_id,

            "score": final_score,

            "difficulty": difficulty

        })

    # =====================================
    # SORT RECOMMENDATIONS
    # =====================================

    candidates.sort(

        key=lambda item: (

            -item["score"],

            item["recipe_id"]

        )

    )

    recommendations = []

    for candidate in candidates[:top_n]:

        recipe = get_recipe_by_id(
            candidate["recipe_id"]
        )

        if recipe is None:

            continue

        recipe["score"] = round(

            candidate["score"] * 100,

            2

        )

        recipe["difficulty"] = candidate[
            "difficulty"
        ]

        recipe["recommendation_type"] = (
            "Preference-Based"
        )

        recommendations.append(recipe)

    return recommendations