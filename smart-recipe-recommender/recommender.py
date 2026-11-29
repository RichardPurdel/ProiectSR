
import pandas as pd
import ast
import re
import unicodedata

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


# 3. Transformarea ingredientelor intr-o lista

def parse_ingredients(value):
    try:
        ingredients = ast.literal_eval(str(value))

        if isinstance(ingredients, list):
            return ingredients

    except (ValueError, SyntaxError):
        pass

    return [str(value)]


# 4. Normalizarea textului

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


# 5. Preprocesarea ingredientelor

def preprocess_ingredients(value):

    ingredients = parse_ingredients(value)

    cleaned = [
        clean_text(ingredient)
        for ingredient in ingredients
    ]

    return " ".join(cleaned)


df["Processed_Ingredients"] = (
    df["Cleaned_Ingredients"].apply(preprocess_ingredients)
)


# 6. Construirea matricei TF-IDF

vectorizer = TfidfVectorizer(
    stop_words="english",
    ngram_range=(1, 2)
)

tfidf_matrix = vectorizer.fit_transform(
    df["Processed_Ingredients"]
)

print("Dimensiunea matricei TF-IDF:", tfidf_matrix.shape)


# 7. Content-Based Filtering

def recommend_recipes(user_ingredients, top_n=10):

    # Preprocesarea ingredientelor introduse
    user_text = clean_text(user_ingredients)

    # Transformarea ingredientelor intr-un vector TF-IDF
    user_vector = vectorizer.transform([user_text])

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

        recommendations.append({
            "id": int(recipe["ID"]),
            "title": recipe["Title"],
            "ingredients": parse_ingredients(
                recipe["Ingredients"]
            ),
            "instructions": recipe["Instructions"],
            "image_name": recipe["Image_Name"],
            "score": round(
                float(similarities[index]) * 100, 2
            )
        })

        if len(recommendations) >= top_n:
            break

    return recommendations


# 8. Testarea algoritmului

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
        print("Nu au fost gasite retete relevante.")

    for position, recipe in enumerate(results, start=1):

        print(f"{position}. {recipe['title']}")
        print(f"Similaritate: {recipe['score']}%")
        print("-" * 50)
