from functools import lru_cache

from langdetect import detect, DetectorFactory
from langdetect.lang_detect_exception import LangDetectException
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


# 2. Detectarea limbii

def detect_language(text):

    try:

        return detect(text)

    except LangDetectException:

        return None


# 3. Traducerea ingredientelor

@lru_cache(maxsize=1000)
def translate_ingredients(text):

    text = text.strip()

    if not text:
        return text

    language = detect_language(text)

    print("Limba detectata:", language)

    # Daca ingredientele sunt deja in engleza

    if language == "en":
        return text

    # Verificarea limbii detectate

    if language not in LANGUAGE_MAP:

        raise ValueError(
            "Could not detect a supported language. "
            "Please try entering your ingredients in English."
        )

    source_language = LANGUAGE_MAP[language]

    print("Cod limba pentru traducere:", source_language)

    try:

        translator = MyMemoryTranslator(
            source=source_language,
            target="en-GB"
        )

        translated_text = translator.translate(text)

        if not translated_text:
            raise ValueError("Empty translation.")

        if "INVALID SOURCE LANGUAGE" in translated_text.upper():
            raise ValueError("Unsupported source language.")

        if "MYMEMORY WARNING" in translated_text.upper():
            raise ValueError("Translation service unavailable.")

        print("Text original:", text)
        print("Text tradus:", translated_text)

        return translated_text

    except Exception as error:

        print("Eroare la traducere:", type(error).__name__)

        raise ValueError(
            "Translation failed. Please try entering "
            "your ingredients in English."
        ) from error


# 4. Testarea traducerii

if __name__ == "__main__":

    ingredients = input("Introdu ingredientele: ")

    try:

        result = translate_ingredients(ingredients)

        print("\nRezultat final:", result)

    except ValueError as error:

        print(error)