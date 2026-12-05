import re
import unicodedata

from functools import lru_cache

from langdetect import (
    detect,
    detect_langs,
    DetectorFactory
)

from langdetect.lang_detect_exception import (
    LangDetectException
)

from deep_translator import MyMemoryTranslator


DetectorFactory.seed = 0


# 1. Corespondenta codurilor de limba

LANGUAGE_MAP = {
    "af": "af-ZA",
    "ar": "ar-SA",
    "bg": "bg-BG",
    "bn": "bn-IN",
    "ca": "ca-ES",
    "cs": "cs-CZ",
    "cy": "cy-GB",
    "da": "da-DK",
    "de": "de-DE",
    "el": "el-GR",
    "en": "en-GB",
    "es": "es-ES",
    "et": "et-EE",
    "fa": "fa-IR",
    "fi": "fi-FI",
    "fr": "fr-FR",
    "gu": "gu-IN",
    "he": "he-IL",
    "hi": "hi-IN",
    "hr": "hr-HR",
    "hu": "hu-HU",
    "id": "id-ID",
    "it": "it-IT",
    "ja": "ja-JP",
    "kn": "kn-IN",
    "ko": "ko-KR",
    "lt": "lt-LT",
    "lv": "lv-LV",
    "mk": "mk-MK",
    "ml": "ml-IN",
    "mr": "mr-IN",
    "ne": "ne-NP",
    "nl": "nl-NL",
    "no": "nb-NO",
    "pa": "pa-IN",
    "pl": "pl-PL",
    "pt": "pt-PT",
    "ro": "ro-RO",
    "ru": "ru-RU",
    "sk": "sk-SK",
    "sl": "sl-SI",
    "so": "so-SO",
    "sq": "sq-AL",
    "sv": "sv-SE",
    "sw": "sw-KE",
    "ta": "ta-IN",
    "te": "te-IN",
    "th": "th-TH",
    "tl": "tl-PH",
    "tr": "tr-TR",
    "uk": "uk-UA",
    "ur": "ur-PK",
    "vi": "vi-VN",
    "zh-cn": "zh-CN",
    "zh-tw": "zh-TW"
}


# Limbi alternative pentru detectarea incerta

FALLBACK_LANGUAGES = (
    "ro",
    "es",
    "fr",
    "it",
    "de",
    "pt"
)


# Numarul maxim de incercari per ingredient

MAX_TRANSLATION_ATTEMPTS = 6


# 2. Normalizarea textului

def normalize_input(text):

    text = unicodedata.normalize(
        "NFKC",
        str(text)
    )

    text = text.strip().lower()

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text


# 3. Detectarea limbii

def detect_language(text):

    try:

        return detect(text)

    except LangDetectException:

        return None


# 4. Detectarea mai multor limbi posibile

def detect_possible_languages(text):

    try:

        detected = detect_langs(text)

        return [
            (item.lang, item.prob)
            for item in detected
            if item.lang in LANGUAGE_MAP
        ]

    except LangDetectException:

        return []


# 5. Verificarea ingredientelor in engleza

@lru_cache(maxsize=5000)
def is_english_ingredient(ingredient):

    from recommender import (
        vectorizer,
        normalize_tfidf_text,
        prepare_ingredient_document,
        ingredient_analyzer
    )

    # Verificarea folosind normalizarea initiala

    normalized = normalize_tfidf_text(
        ingredient
    )

    words = normalized.split()

    vocabulary = vectorizer.vocabulary_

    if words and all(
        word in vocabulary
        for word in words
    ):

        return True

    # Verificarea folosind noua preprocesare TF-IDF

    document = prepare_ingredient_document(
        [ingredient]
    )

    tokens = [
        token
        for token in ingredient_analyzer(document)
        if " " not in token
    ]

    if not tokens:

        return False

    return all(
        token in vocabulary
        for token in tokens
    )


# 6. Traducerea unui ingredient

@lru_cache(maxsize=5000)
def translate_single_ingredient(
    ingredient,
    language
):

    if language == "en":

        return ingredient

    if language not in LANGUAGE_MAP:

        raise ValueError(
            "Could not detect a supported language."
        )

    source_language = LANGUAGE_MAP[language]

    try:

        translator = MyMemoryTranslator(
            source=source_language,
            target="en-GB"
        )

        translated = translator.translate(
            ingredient
        )

        if not translated:

            raise ValueError(
                "Empty translation."
            )

        invalid_messages = (
            "INVALID SOURCE LANGUAGE",
            "MYMEMORY WARNING",
            "QUERY LENGTH LIMIT EXCEEDED",
            "PLEASE SELECT TWO DISTINCT LANGUAGES"
        )

        if any(
            message in translated.upper()
            for message in invalid_messages
        ):

            raise ValueError(
                "Translation service unavailable."
            )

        return normalize_input(translated)

    except Exception as error:

        print(
            "Eroare la traducere:",
            type(error).__name__
        )

        raise ValueError(
            "Translation failed. Please try entering "
            "your ingredients in English."
        ) from error


# 7. Stabilirea limbilor candidate

def get_candidate_languages(
    ingredient,
    context_languages
):

    candidates = []

    individual_languages = (
        detect_possible_languages(ingredient)
    )

    def add_language(language):

        if (
            language in LANGUAGE_MAP
            and language != "en"
            and language not in candidates
        ):

            candidates.append(language)

    word_count = len(
        ingredient.split()
    )

    # Pentru expresii mai lungi, acordam prioritate
    # detectarii individuale.

    if word_count >= 3:

        for language, probability in individual_languages:

            add_language(language)

    # Pentru ingrediente scurte, folosim contextul.

    for language, probability in context_languages:

        add_language(language)

    # Adaugam limbile detectate individual.

    for language, probability in individual_languages:

        add_language(language)

    # Daca detectarea initiala nu produce o traducere
    # valida, incercam limbi alternative.

    for language in FALLBACK_LANGUAGES:

        add_language(language)

    return candidates[:MAX_TRANSLATION_ATTEMPTS]


# 8. Traducerea cu verificarea rezultatului

def translate_with_validation(
    ingredient,
    context_languages
):

    candidates = get_candidate_languages(
        ingredient,
        context_languages
    )

    print(
        f"Limbi candidate pentru '{ingredient}':",
        candidates
    )

    first_translation = None

    for language in candidates:

        try:

            translated = translate_single_ingredient(
                ingredient,
                language
            )

        except ValueError:

            continue

        print(
            f"Incercare [{language}]: "
            f"{ingredient} -> {translated}"
        )

        # O traducere identica nu este suficienta
        # daca ingredientul nu a fost recunoscut
        # initial ca fiind in engleza.

        if translated == ingredient:

            continue

        # Verificam daca traducerea exista
        # in vocabularul ingredientelor.

        if is_english_ingredient(translated):

            print(
                "Traducere validata:",
                translated
            )

            return translated

        # Pastram prima traducere diferita de original.
        # Datasetul nu contine toate ingredientele
        # existente in limba engleza.

        if first_translation is None:

            first_translation = translated

    # Daca nicio traducere nu a fost identificata
    # in vocabular, pastram prima traducere obtinuta.

    if first_translation is not None:

        print(
            "Traducere fara confirmare in vocabular:",
            first_translation
        )

        return first_translation

    raise ValueError(
        f"Could not translate '{ingredient}'. "
        "Please try entering this ingredient in English."
    )


# 9. Traducerea listei de ingrediente

@lru_cache(maxsize=1000)
def translate_ingredients(text):

    # Separarea ingredientelor

    ingredients = [
        normalize_input(ingredient)
        for ingredient in re.split(
            r"[,;\n]+",
            text
        )
        if ingredient.strip()
    ]

    if not ingredients:

        return ""

    # Identificarea ingredientelor deja in engleza

    english_flags = [
        is_english_ingredient(ingredient)
        for ingredient in ingredients
    ]

    foreign_ingredients = [
        ingredient
        for ingredient, is_english in zip(
            ingredients,
            english_flags
        )
        if not is_english
    ]

    # Detectarea limbilor folosind contextul

    context_languages = []

    if foreign_ingredients:

        context_languages = detect_possible_languages(
            ", ".join(foreign_ingredients)
        )

    print(
        "Limbi detectate pentru context:",
        context_languages
    )

    translated_ingredients = []

    for ingredient, is_english in zip(
        ingredients,
        english_flags
    ):

        # Ingredientele in engleza raman neschimbate

        if is_english:

            translated_ingredients.append(
                ingredient
            )

            print(
                f"{ingredient} -> deja in engleza"
            )

            continue

        # Traducerea cu verificarea rezultatului

        translated = translate_with_validation(
            ingredient,
            context_languages
        )

        translated_ingredients.append(
            translated
        )

        print(
            f"{ingredient} -> {translated}"
        )

    result = ", ".join(
        translated_ingredients
    )

    print("Text original:", text)

    print("Text tradus:", result)

    return result


# 10. Testarea traducerii

if __name__ == "__main__":

    ingredients = input(
        "Introdu ingredientele: "
    )

    try:

        result = translate_ingredients(
            ingredients
        )

        print(
            "\nRezultat final:",
            result
        )

    except ValueError as error:

        print(error)