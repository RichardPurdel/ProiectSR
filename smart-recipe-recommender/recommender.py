import pandas as pd
import ast
import re
import unicodedata

from time_estimator import (
    estimate_preparation_time,
    format_preparation_time
)

from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


# 1. Incarcarea datasetului

DATA_PATH = Path(__file__).parent / "data" / "recipes.csv"

df = pd.read_csv(DATA_PATH)

df = df.rename(columns={"Unnamed: 0": "ID"})

print("Numar initial de retete:", len(df))


# 2. Eliminarea retetelor incomplete

df = df.dropna(
    subset=[
        "Title",
        "Ingredients",
        "Instructions",
        "Cleaned_Ingredients"
    ]
).reset_index(drop=True)

print("Numar retete dupa curatare:", len(df))


# 3. Calcularea timpului estimat

df["Estimated_Time"] = df["Instructions"].apply(
    estimate_preparation_time
)

TIME_BY_ID = dict(
    zip(df["ID"], df["Estimated_Time"])
)


def matches_time(recipe_id, max_time=None):

    value = TIME_BY_ID.get(recipe_id)

    return max_time is None or (
        pd.notna(value) and value <= max_time
    )


# 4. Transformarea ingredientelor intr-o lista

def parse_ingredients(value):

    try:

        ingredients = ast.literal_eval(str(value))

        if isinstance(ingredients, list):
            return ingredients

    except (ValueError, SyntaxError):
        pass

    return [str(value)]


# 5. Normalizarea textului

def clean_text(text):

    text = unicodedata.normalize("NFKC", str(text))

    # Transformarea in litere mici

    text = text.lower()

    # Eliminarea numerelor

    text = re.sub(r"\d+", " ", text)

    # Eliminarea caracterelor speciale

    text = re.sub(r"[^a-z\s]", " ", text)

    # Eliminarea unitatilor de masura

    text = re.sub(
        r"\b(cup|cups|tsp|tbsp|tablespoon|tablespoons|"
        r"teaspoon|teaspoons|oz|ounce|ounces|lb|lbs|"
        r"pound|pounds|gram|grams|kg|ml)\b",
        " ",
        text
    )

    # Eliminarea termenilor nerelevanti

    text = re.sub(
        r"\b(chopped|sliced|diced|minced|finely|"
        r"divided|freshly|peeled|optional)\b",
        " ",
        text
    )

    # Eliminarea spatiilor multiple

    text = re.sub(r"\s+", " ", text).strip()

    return text


# 6. Preprocesarea ingredientelor

def preprocess_ingredients(value):

    ingredients = parse_ingredients(value)

    cleaned = [
        clean_text(ingredient)
        for ingredient in ingredients
    ]

    return " ".join(cleaned)


df["Processed_Ingredients"] = (
    df["Cleaned_Ingredients"].apply(
        preprocess_ingredients
    )
)


# 7. Construirea matricei TF-IDF

vectorizer = TfidfVectorizer(
    stop_words="english",
    ngram_range=(1, 2)
)

tfidf_matrix = vectorizer.fit_transform(
    df["Processed_Ingredients"]
)

print(
    "Dimensiunea matricei TF-IDF:",
    tfidf_matrix.shape
)


# 8. Normalizarea cuvintelor pentru comparare

def normalize_word(word):

    irregular_words = {
        "potatoes": "potato",
        "tomatoes": "tomato",
        "leaves": "leaf",
        "cloves": "clove"
    }

    if word in irregular_words:
        return irregular_words[word]

    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"

    if len(word) > 3 and word.endswith("s"):

        if not word.endswith(("ss", "us", "is")):
            return word[:-1]

    return word


def ingredient_tokens(ingredient):

    cleaned = clean_text(ingredient)

    return {
        normalize_word(word)
        for word in cleaned.split()
    }


# 9. Prelucrarea ingredientelor utilizatorului

def parse_user_ingredients(user_ingredients):

    ingredients = re.split(
        r"[,;\n]+",
        user_ingredients
    )

    return [
        ingredient.strip()
        for ingredient in ingredients
        if clean_text(ingredient)
    ]


# 10. Verificarea ingredientelor disponibile

def ingredient_matches(
    recipe_ingredient,
    user_ingredients
):

    recipe_tokens = ingredient_tokens(
        recipe_ingredient
    )

    if not recipe_tokens:
        return False

    for user_ingredient in user_ingredients:

        user_tokens = ingredient_tokens(
            user_ingredient
        )

        if not user_tokens:
            continue

        if user_tokens.issubset(recipe_tokens):
            return True

    return False


# 11. Calcularea ingredientelor disponibile si lipsa

def calculate_ingredient_coverage(
    recipe_ingredients,
    user_ingredients
):

    available_ingredients = []

    missing_ingredients = []

    for ingredient in recipe_ingredients:

        if not clean_text(ingredient):
            continue

        if ingredient_matches(
            ingredient,
            user_ingredients
        ):

            available_ingredients.append(ingredient)

        else:

            missing_ingredients.append(ingredient)

    available_count = len(available_ingredients)

    missing_count = len(missing_ingredients)

    total_count = available_count + missing_count

    if total_count > 0:

        coverage = round(
            available_count / total_count * 100,
            2
        )

    else:

        coverage = 0

    return {
        "available_ingredients": available_ingredients,
        "missing_ingredients": missing_ingredients,
        "available_count": available_count,
        "missing_count": missing_count,
        "total_count": total_count,
        "coverage": coverage
    }


# 12. Content-Based Filtering

def recommend_recipes(
    user_ingredients,
    top_n=10,
    max_time=None
):

    # Preprocesarea ingredientelor introduse

    user_text = clean_text(user_ingredients)

    user_ingredients_list = parse_user_ingredients(
        user_ingredients
    )

    # Transformarea ingredientelor intr-un vector TF-IDF

    user_vector = vectorizer.transform(
        [user_text]
    )

    # Calcularea similaritatii cosinus

    similarities = cosine_similarity(
        user_vector,
        tfidf_matrix
    ).flatten()

    # Sortarea retetelor dupa similaritate

    indices = similarities.argsort()[::-1]

    recommendations = []

    for index in indices:

        if similarities[index] <= 0:
            continue

        recipe = df.iloc[index]

        # Filtrarea dupa timpul disponibil

        if not matches_time(recipe["ID"], max_time):
            continue

        # Lista ingredientelor curatate

        cleaned_ingredients = parse_ingredients(
            recipe["Cleaned_Ingredients"]
        )

        # Calcularea ingredientelor disponibile si lipsa

        coverage_data = calculate_ingredient_coverage(
            cleaned_ingredients,
            user_ingredients_list
        )

        recommendations.append({

            "id": int(recipe["ID"]),

            "title": recipe["Title"],

            "formatted_time": format_preparation_time(
                recipe["Estimated_Time"]
            ),

            "ingredients": parse_ingredients(
                recipe["Ingredients"]
            ),

            "instructions": recipe["Instructions"],

            "image_name": recipe["Image_Name"],

            "score": round(
                float(similarities[index]) * 100,
                2
            ),

            "available_ingredients":
                coverage_data["available_ingredients"],

            "missing_ingredients":
                coverage_data["missing_ingredients"],

            "available_count":
                coverage_data["available_count"],

            "missing_count":
                coverage_data["missing_count"],

            "total_count":
                coverage_data["total_count"],

            "coverage":
                coverage_data["coverage"]

        })

        if len(recommendations) >= top_n:
            break

    return recommendations


# 13. Obtinerea unei retete dupa ID

def get_recipe_by_id(recipe_id):

    recipe_rows = df[df["ID"] == recipe_id]

    if recipe_rows.empty:
        return None

    recipe = recipe_rows.iloc[0]

    return {

        "id": int(recipe["ID"]),

        "title": recipe["Title"],

        "formatted_time": format_preparation_time(
            recipe["Estimated_Time"]
        ),

        "ingredients": parse_ingredients(
            recipe["Ingredients"]
        ),

        "cleaned_ingredients": parse_ingredients(
            recipe["Cleaned_Ingredients"]
        ),

        "instructions": recipe["Instructions"],

        "image_name": recipe["Image_Name"]

    }


# 14. Testarea algoritmului

if __name__ == "__main__":

    ingredients = input(
        "\nIntrodu ingredientele disponibile: "
    )

    results = recommend_recipes(
        ingredients,
        top_n=5
    )

    print("\nRECOMANDARI:\n")

    if not results:

        print(
            "Nu au fost gasite retete relevante."
        )

    for position, recipe in enumerate(
        results,
        start=1
    ):

        print(
            f"{position}. {recipe['title']}"
        )

        print(
            f"Similaritate: {recipe['score']}%"
        )

        print(
            f"Ingrediente disponibile: "
            f"{recipe['available_count']}/"
            f"{recipe['total_count']}"
        )

        print(
            f"Acoperire ingrediente: "
            f"{recipe['coverage']}%"
        )

        print("\nIngrediente disponibile:")

        for ingredient in recipe["available_ingredients"]:

            print(f"  + {ingredient}")

        print("\nIngrediente lipsa:")

        for ingredient in recipe["missing_ingredients"]:

            print(f"  - {ingredient}")

        print("-" * 60)