import pandas as pd
import ast
import re
import unicodedata

from time_estimator import (
    estimate_preparation_time,
    format_preparation_time
)

from pathlib import Path
from sklearn.feature_extraction.text import (
    TfidfVectorizer,
    ENGLISH_STOP_WORDS
)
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

    text = text.lower()

    text = re.sub(r"\d+", " ", text)

    text = re.sub(r"[^a-z\s]", " ", text)

    text = re.sub(
        r"\b(cup|cups|tsp|tbsp|tablespoon|tablespoons|"
        r"teaspoon|teaspoons|oz|ounce|ounces|lb|lbs|"
        r"pound|pounds|gram|grams|kg|ml)\b",
        " ",
        text
    )

    text = re.sub(
        r"\b(chopped|sliced|diced|minced|finely|"
        r"divided|freshly|peeled|optional)\b",
        " ",
        text
    )

    text = re.sub(r"\s+", " ", text).strip()

    return text


# 6. Normalizarea singularului si pluralului

def normalize_word(word):

    irregular_words = {
        "potatoes": "potato",
        "tomatoes": "tomato",
        "leaves": "leaf",
        "cloves": "clove",
        "knives": "knife",
        "loaves": "loaf",
        "halves": "half"
    }

    if word in irregular_words:
        return irregular_words[word]

    unchanged_words = {
        "asparagus",
        "couscous",
        "molasses",
        "hummus",
        "citrus",
        "watercress",
        "swiss"
    }

    if word in unchanged_words:
        return word

    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"

    if len(word) > 3 and word.endswith("s"):

        if not word.endswith(("ss", "us", "is")):
            return word[:-1]

    return word


# 7. Normalizarea comuna a cuvintelor

def normalize_tfidf_text(text):

    text = clean_text(text)

    return " ".join(
        normalize_word(word)
        for word in text.split()
    )


# 8. Identificarea echipamentelor

EQUIPMENT_KEYWORDS = (
    "mandoline",
    "mandolin",
    "baking sheet",
    "baking tray",
    "cookie sheet",
    "thermometer",
    "food processor",
    "blender",
    "stand mixer",
    "electric mixer",
    "rolling pin",
    "parchment paper",
    "aluminum foil",
    "aluminium foil",
    "cheesecloth",
    "kitchen twine",
    "skewer",
    "skewers",
    "cake pan",
    "muffin tin",
    "muffin pan",
    "baking pan",
    "baking dish",
    "wire rack",
    "fine mesh sieve",
    "fine-mesh sieve",
    "pastry bag",
    "pastry brush",
    "piping bag",
    "cookie cutter",
    "kitchen scale",
    "dutch oven",
    "slow cooker",
    "pressure cooker",
    "measuring cup",
    "measuring spoon",
    "ice cream maker",
    "springform pan",
    "pizza stone",
    "kitchen scissors",
    "wooden spoon",
    "plastic wrap"
)


def is_equipment(ingredient):

    text = str(ingredient).lower().strip()

    if re.match(
        r"^(special\s+)?equipment\b",
        text
    ):
        return True

    text = re.sub(
        r"\([^)]*\)",
        "",
        text
    )

    text = text.split(",")[0].strip()

    for keyword in EQUIPMENT_KEYWORDS:

        pattern = (
            r"\b" + re.escape(keyword) + r"s?\s*$"
        )

        if re.search(pattern, text):
            return True

    return False


# 9. Curatarea ingredientelor pentru afisare

def clean_display_ingredient(ingredient):

    text = unicodedata.normalize(
        "NFKC",
        str(ingredient)
    ).strip()

    # Normalizarea fractiilor Unicode

    text = text.replace("⁄", "/")

    # Eliminarea informatiilor dintre paranteze

    text = re.sub(
        r"\([^)]*\)",
        " ",
        text
    )

    # Eliminarea cantitatilor de la inceput

    text = re.sub(
        r"^(?:(?:about|approximately)\s+)?"
        r"(?:\d+(?:[.,]\d+)?(?:\s*/\s*\d+)?"
        r"(?:\s*[-–]\s*\d+(?:\s*/\s*\d+)?)?"
        r"\s*)+",
        "",
        text,
        flags=re.IGNORECASE
    )

    # Eliminarea unitatilor de masura

    text = re.sub(
        r"^(?:cups?|tablespoons?|teaspoons?|"
        r"tbsp\.?|tsp\.?|ounces?|oz\.?|"
        r"pounds?|lbs?\.?|kilograms?|kg|"
        r"grams?|g|milliliters?|ml|"
        r"liters?|litres?|l|"
        r"quarts?|pints?|gallons?|"
        r"pinches?|dashes?|handfuls?|"
        r"packages?|packets?|cans?|"
        r"bottles?|bunches?|sticks?|"
        r"slices?|pieces?)\b\s*",
        "",
        text,
        flags=re.IGNORECASE
    )

    # Eliminarea cuvantului "of"

    text = re.sub(
        r"^of\s+",
        "",
        text,
        flags=re.IGNORECASE
    )

    # Eliminarea detaliilor suplimentare

    text = re.split(
        r",|\bsuch as\b|\bfor serving\b|"
        r"\bfor garnish\b|\bto taste\b|"
        r"\bas needed\b|\bfor frying\b",
        text,
        maxsplit=1,
        flags=re.IGNORECASE
    )[0]

    # Eliminarea termenilor de preparare

    text = re.sub(
        r"\b(chopped|sliced|diced|minced|"
        r"finely|coarsely|divided|freshly|"
        r"peeled|optional|seeded|"
        r"trimmed|drained|rinsed|"
        r"crushed|grated|softened|"
        r"melted|sifted|beaten|"
        r"room temperature)\b",
        " ",
        text,
        flags=re.IGNORECASE
    )

    # Eliminarea dimensiunilor

    text = re.sub(
        r"^(?:(?:small|medium|large|extra-large)\s+)+",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    ).strip(" ,;:-.")

    if not text:
        return ""

    return text[0].upper() + text[1:]


# 10. Preprocesarea avansata pentru TF-IDF

def prepare_ingredient_document(ingredients):

    cleaned = []

    for ingredient in ingredients:

        # Excluderea echipamentelor

        if is_equipment(ingredient):
            continue

        # Curatarea cantitatilor si a detaliilor

        name = clean_display_ingredient(
            ingredient
        )

        # Eliminarea termenilor suplimentari

        name = re.sub(
            r"\b(?:smashed|chilled|approximately)\b",
            " ",
            name,
            flags=re.IGNORECASE
        )

        # Eliminarea cantitatilor de tipul "15 to 20"

        name = re.sub(
            r"^\s*to\s+\d+\s*",
            "",
            name,
            flags=re.IGNORECASE
        )

        # Normalizarea singularului si pluralului

        name = normalize_tfidf_text(name)

        if name:
            cleaned.append(name)

    # Separatorul pastreaza limitele ingredientelor

    return " | ".join(cleaned)


# 11. Preprocesarea ingredientelor din dataset

def preprocess_ingredients(value):

    ingredients = parse_ingredients(value)

    return prepare_ingredient_document(
        ingredients
    )


# 12. Analizor personalizat pentru TF-IDF

def ingredient_analyzer(document):

    # Fiecare ingredient este analizat separat

    for ingredient in document.split("|"):

        words = [
            word
            for word in ingredient.split()
            if len(word) >= 2
            and word not in ENGLISH_STOP_WORDS
        ]

        # Unigrame

        yield from words

        # Bigrame formate doar in interiorul
        # aceluiasi ingredient

        yield from (
            a + " " + b
            for a, b in zip(words, words[1:])
        )


# 13. Construirea matricei TF-IDF

df["Processed_Ingredients"] = (
    df["Cleaned_Ingredients"].apply(
        preprocess_ingredients
    )
)

vectorizer = TfidfVectorizer(
    analyzer=ingredient_analyzer
)

tfidf_matrix = vectorizer.fit_transform(
    df["Processed_Ingredients"]
)

print(
    "Dimensiunea matricei TF-IDF:",
    tfidf_matrix.shape
)


# 14. Transformarea ingredientelor in token-uri

def ingredient_tokens(ingredient):

    normalized = normalize_tfidf_text(
        ingredient
    )

    return set(normalized.split())


# 15. Prelucrarea ingredientelor utilizatorului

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


# 16. Verificarea ingredientelor disponibile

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


# 17. Calcularea ingredientelor disponibile si lipsa

def calculate_ingredient_coverage(
    recipe_ingredients,
    user_ingredients
):

    available_ingredients = []

    missing_ingredients = []

    for ingredient in recipe_ingredients:

        # Excluderea echipamentelor

        if is_equipment(ingredient):
            continue

        # Curatarea denumirii pentru afisare

        display_ingredient = clean_display_ingredient(
            ingredient
        )

        if not clean_text(display_ingredient):
            continue

        # Verificarea ingredientului original

        if ingredient_matches(
            ingredient,
            user_ingredients
        ):

            available_ingredients.append(
                display_ingredient
            )

        else:

            missing_ingredients.append(
                display_ingredient
            )

    available_count = len(
        available_ingredients
    )

    missing_count = len(
        missing_ingredients
    )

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


# 18. Content-Based Filtering

def recommend_recipes(
    user_ingredients,
    top_n=10,
    max_time=None
):

    if top_n <= 0:
        return []

    # Separarea ingredientelor utilizatorului

    user_ingredients_list = parse_user_ingredients(
        user_ingredients
    )

    # Aplicarea aceleiasi preprocesari ca pentru dataset

    user_text = prepare_ingredient_document(
        user_ingredients_list
    )

    print(
        "Ingrediente primite:",
        user_ingredients
    )

    print(
        "Ingrediente normalizate pentru TF-IDF:",
        user_text
    )

    if not user_text:
        return []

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

            # Lista originala, cu gramaje si cantitati

            "ingredients": parse_ingredients(
                recipe["Ingredients"]
            ),

            "instructions": recipe["Instructions"],

            "image_name": recipe["Image_Name"],

            # Scorul calculat prin Cosine Similarity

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


# 19. Obtinerea unei retete dupa ID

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


# 20. Testarea algoritmului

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
            f"Timp estimat: {recipe['formatted_time']}"
        )

        print(
            f"Ingrediente disponibile: "
            f"{recipe['available_count']}/"
            f"{recipe['total_count']}"
        )

        print("\nIngrediente disponibile:")

        for ingredient in recipe["available_ingredients"]:

            print(f"  + {ingredient}")

        print("\nIngrediente lipsa:")

        for ingredient in recipe["missing_ingredients"]:

            print(f"  - {ingredient}")

        print("-" * 60)