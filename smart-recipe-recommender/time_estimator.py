# import re
# import math

# PATTERN = re.compile(
#     r"\b(\d+(?:\.\d+)?)"
#     r"(?:\s*(?:-|–|—|to)\s*(\d+(?:\.\d+)?))?"
#     r"\s*"
#     r"(seconds?|secs?|minutes?|mins?|hours?|hrs?|days?)\b",
#     re.I
# )


# def estimate_preparation_time(instructions):

#     if not isinstance(instructions, str):
#         return None

#     text = instructions.lower()

#     text = re.sub(
#         r"(\d+)\s*½",
#         lambda m: str(float(m[1]) + .5),
#         text
#     )

#     text = text.replace("½", "0.5")

#     for old, new in {
#         "an hour and a half": "90 minutes",
#         "half an hour": "30 minutes",
#         "an hour": "1 hour",
#         "overnight": "8 hours"
#     }.items():

#         text = re.sub(
#             r"\b" + old + r"\b",
#             new,
#             text
#         )

#     total = 0

#     for a, b, unit in PATTERN.findall(text):

#         value = max(float(a), float(b or a))

#         total += value * (
#             1 / 60 if unit.startswith("sec")
#             else 60 if unit.startswith(("hour", "hr"))
#             else 1440 if unit.startswith("day")
#             else 1
#         )

#     return math.ceil(total) if total > 0 else None


# def format_preparation_time(minutes):

#     if minutes is None or math.isnan(float(minutes)):
#         return "Time unavailable"

#     h, m = divmod(int(minutes), 60)

#     return (
#         (f"{h} h " if h else "")
#         + (f"{m} min" if m or not h else "")
#     )
import re
import math


# =========================================
# NUMBER WORDS
# =========================================

NUMBER_WORDS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
    "thirty": 30,
    "forty": 40,
    "fifty": 50,
    "sixty": 60,
    "seventy": 70,
    "eighty": 80,
    "ninety": 90
}


# =========================================
# TIME EXPRESSIONS
# =========================================

TIME_PATTERN = re.compile(
    r"\b(\d+(?:\.\d+)?)"
    r"(?:\s*(?:-|–|—|to|or)\s*(\d+(?:\.\d+)?))?"
    r"\s*[- ]?\s*"
    r"(seconds?|secs?|minutes?|mins?|"
    r"hours?|hrs?|days?|weeks?|months?|years?)\b",
    re.IGNORECASE
)


# =========================================
# STORAGE AND CONSUMPTION EXPRESSIONS
# =========================================

EXCLUDED_PATTERNS = [

    # Storage and preservation

    r"\b(?:store|stored|storage|storing)\b",
    r"\b(?:keeps|will keep|can keep|may keep)\b",
    r"\bkeep refrigerated\b",
    r"\bkeep frozen\b",
    r"\bkeep in (?:the )?(?:fridge|refrigerator|freezer)\b",
    r"\bshelf[\s-]?life\b",
    r"\bleftovers?\b",
    r"\bcan be refrigerated\b",
    r"\bcan be frozen\b",
    r"\bmay be refrigerated\b",
    r"\bmay be frozen\b",
    r"\bwill last\b",
    r"\blasts? for\b",
    r"\bstays? fresh\b",
    r"\bremains? fresh\b",
    r"\bfor longer storage\b",
    r"\bfor future use\b",
    r"\bfor later use\b",

    # Consumption and expiration

    r"\b(?:consume|consumed|consuming)\b",
    r"\bbest (?:eaten|consumed|served|used|enjoyed)\b",
    r"\beat within\b",
    r"\buse within\b",
    r"\bserve within\b",
    r"\benjoy within\b",
    r"\bshould be eaten\b",
    r"\bshould be consumed\b",
    r"\bexpiration\b",
    r"\bexpires?\b",
    r"\bbefore it spoils\b",
    r"\bdiscard after\b",
    r"\bdiscard within\b",

    # Optional preparation in advance

    r"\bcan be made\b",
    r"\bcan be prepared\b",
    r"\bmay be made\b",
    r"\bmay be prepared\b",
    r"\bcan be baked\b",
    r"\bcan be cooked\b",
    r"\bcan be assembled\b",
    r"\bcan be done\b",
    r"\bmake ahead\b",
    r"\bprepare ahead\b",
    r"\bdo ahead\b",
    r"\badvance preparation\b",

    # Reheating

    r"\breheat leftovers?\b",
    r"\bwhen reheating\b",
    r"\bto reheat\b"
]


EXCLUDED_PATTERN = re.compile(
    "|".join(EXCLUDED_PATTERNS),
    re.IGNORECASE
)


# =========================================
# COOKING ACTIONS
# =========================================

COOKING_ACTIONS = [

    "cook",
    "bake",
    "boil",
    "simmer",
    "fry",
    "roast",
    "grill",
    "steam",
    "saute",
    "sauté",
    "microwave",
    "heat",
    "preheat",
    "stir",
    "mix",
    "whisk",
    "beat",
    "knead",
    "chop",
    "slice",
    "blend",
    "marinate",
    "rest",
    "rise",
    "ferment",
    "proof",
    "soak",
    "chill",
    "cool",
    "refrigerate",
    "freeze",
    "thaw",
    "defrost",
    "drain",
    "reduce",
    "broil",
    "toast",
    "sear",
    "poach",
    "sweat",
    "stand",
    "wait",
    "set",
    "dry",
    "smoke",
    "sauté",
    "sweat",
    "sift",
    "fold",
    "dissolve",
    "soften",
    "melt"

]


COOKING_PATTERN = re.compile(
    r"\b(?:"
    + "|".join(
        re.escape(action)
        for action in COOKING_ACTIONS
    )
    + r")\b",
    re.IGNORECASE
)


# =========================================
# NORMALIZE FRACTIONS
# =========================================

def normalize_fractions(text):

    fractions = {
        "½": 0.5,
        "¼": 0.25,
        "¾": 0.75,
        "⅓": 1 / 3,
        "⅔": 2 / 3,
        "⅛": 0.125,
        "⅜": 0.375,
        "⅝": 0.625,
        "⅞": 0.875
    }

    for symbol, value in fractions.items():

        # Example: 1½ hours

        text = re.sub(
            r"(\d+)\s*" + re.escape(symbol),
            lambda match: str(
                float(match.group(1)) + value
            ),
            text
        )

        text = text.replace(
            symbol,
            str(value)
        )

    # Example: 1 1/2 hours

    text = re.sub(
        r"\b(\d+)\s+(\d+)/([1-9]\d*)\b",
        lambda match: str(
            float(match.group(1))
            + float(match.group(2))
            / float(match.group(3))
        ),
        text
    )

    # Example: 1/2 hour

    text = re.sub(
        r"\b(\d+)/([1-9]\d*)\b",
        lambda match: str(
            float(match.group(1))
            / float(match.group(2))
        ),
        text
    )

    return text


# =========================================
# NORMALIZE NUMBER WORDS
# =========================================

def normalize_number_words(text):

    tens = (
        "twenty|thirty|forty|fifty|"
        "sixty|seventy|eighty|ninety"
    )

    units = (
        "one|two|three|four|five|"
        "six|seven|eight|nine"
    )

    # Example: twenty-five minutes

    text = re.sub(
        rf"\b({tens})[- ]({units})\b",
        lambda match: str(
            NUMBER_WORDS[match.group(1)]
            + NUMBER_WORDS[match.group(2)]
        ),
        text
    )

    for word in sorted(
        NUMBER_WORDS,
        key=len,
        reverse=True
    ):

        text = re.sub(
            r"\b" + re.escape(word) + r"\b",
            str(NUMBER_WORDS[word]),
            text
        )

    return text


# =========================================
# NORMALIZE TIME EXPRESSIONS
# =========================================

def normalize_time_text(text):

    text = text.lower()

    text = normalize_fractions(text)

    replacements = {

        "an hour and a half": "90 minutes",
        "one and a half hours": "90 minutes",

        "half an hour": "30 minutes",
        "half hour": "30 minutes",

        "a quarter of an hour": "15 minutes",
        "quarter of an hour": "15 minutes",
        "three quarters of an hour": "45 minutes",

        "a couple of minutes": "2 minutes",
        "a couple of hours": "2 hours",

        "an hour": "1 hour",
        "a minute": "1 minute",
        "a second": "1 second",
        "a day": "1 day",
        "a week": "1 week",
        "a month": "1 month",

        "overnight": "8 hours"

    }

    for original in sorted(
        replacements,
        key=len,
        reverse=True
    ):

        text = re.sub(
            r"\b" + re.escape(original) + r"\b",
            replacements[original],
            text
        )

    text = normalize_number_words(text)

    # Example: 2 and a half hours

    text = re.sub(
        r"\b(\d+)\s+and\s+a\s+half\s+"
        r"(hours?|minutes?|days?)\b",
        lambda match: (
            str(float(match.group(1)) + 0.5)
            + " "
            + match.group(2)
        ),
        text
    )

    return text


# =========================================
# CONVERT TIME TO MINUTES
# =========================================

def convert_to_minutes(value, unit):

    unit = unit.lower()

    if unit.startswith(("second", "sec")):
        return value / 60

    if unit.startswith(("minute", "min")):
        return value

    if unit.startswith(("hour", "hr")):
        return value * 60

    if unit.startswith("day"):
        return value * 1440

    if unit.startswith("week"):
        return value * 10080

    if unit.startswith("month"):
        return value * 43200

    if unit.startswith("year"):
        return value * 525600

    return 0


# =========================================
# REMOVE OPTIONAL PARENTHETICAL NOTES
# =========================================

def remove_optional_notes(text):

    def replace_note(match):

        content = match.group(1)

        if EXCLUDED_PATTERN.search(content):
            return " "

        if re.search(
            r"\b(?:make|prepare|assemble|cook|bake)"
            r"\b.{0,80}\bahead\b",
            content
        ):
            return " "

        return match.group(0)

    return re.sub(
        r"\(([^()]*)\)",
        replace_note,
        text
    )


# =========================================
# SPLIT INSTRUCTIONS INTO SENTENCES
# =========================================

def split_instructions(text):

    sentences = re.split(
        r"(?<!\d)\.(?!\d)"
        r"|(?<=\d)\.(?!\d)"
        r"|[!?;\n]+",
        text
    )

    return [
        sentence.strip()
        for sentence in sentences
        if sentence.strip()
    ]


# =========================================
# SPLIT SENTENCES INTO ACTIONS
# =========================================

def split_actions(sentence):

    actions = re.split(

        # Consecutive actions

        r"\b(?:and then|then|afterwards|"
        r"after that|finally)\b"

        # New cooking or storage action

        r"|\band\s+(?=(?:store|consume|eat|"
        r"serve|use|keep|refrigerate|freeze|"
        r"cook|bake|boil|simmer|fry|roast|"
        r"grill|chill|cool|marinate|reheat)\b)"

        # Separate storage and consumption notes

        r"|,\s*(?=(?:store|consume|eat|"
        r"keep|leftovers|best eaten|"
        r"best consumed|best served|"
        r"can be made|can be prepared|"
        r"can be frozen)\b)",

        sentence

    )

    return [
        action.strip()
        for action in actions
        if action.strip()
    ]


# =========================================
# CHECK EXCLUDED DURATIONS
# =========================================

def is_excluded_duration(action, match):

    before = action[:match.start()]

    after = action[match.end():]

    excluded_matches = list(
        EXCLUDED_PATTERN.finditer(before)
    )

    cooking_matches = list(
        COOKING_PATTERN.finditer(before)
    )

    last_excluded = (
        excluded_matches[-1].end()
        if excluded_matches
        else -1
    )

    last_cooking = (
        cooking_matches[-1].end()
        if cooking_matches
        else -1
    )

    # Optional preparation in advance

    if re.match(
        r"\s*(?:ahead|in advance|"
        r"before it spoils)\b",
        after
    ):
        return True

    if re.search(
        r"\b(?:can|may)\s+be\s+"
        r"(?:made|prepared|stored|frozen|"
        r"refrigerated|assembled|baked|cooked)\b",
        before
    ):
        return True

    # Storage or consumption action

    if last_excluded >= 0:

        if last_excluded >= last_cooking:
            return True

    # Consumption deadlines

    if re.search(
        r"\b(?:eat|consume|serve|use|"
        r"enjoy|discard|finish)"
        r"\s+(?:within|after|by)\s*$",
        before
    ):
        return True

    # Storage period

    if re.match(
        r"\s*(?:of storage|shelf life|"
        r"in storage)\b",
        after
    ):
        return True

    # Refrigeration or freezing for storage

    if re.search(
        r"\b(?:refrigerate|freeze|keep|store)\b"
        r".{0,70}\bup to\s*$",
        before
    ):

        required_preparation = re.search(
            r"\b(?:until|before baking|"
            r"before cooking|before serving|"
            r"until firm|until set)\b",
            after
        )

        if not required_preparation:
            return True

    # Optional storage in an airtight container

    if re.search(
        r"\b(?:airtight|sealed)\s+container\b",
        before
    ):

        if re.search(
            r"\b(?:store|keep|last|fresh)\b",
            before
        ):
            return True

    # Storage notes appearing after a duration

    if re.match(
        r"\s*(?:of shelf life|"
        r"before expiration)\b",
        after
    ):
        return True

    return False


# =========================================
# GET DURATION FROM REGEX MATCH
# =========================================

def get_match_minutes(match):

    first_value = float(
        match.group(1)
    )

    second_value = match.group(2)

    unit = match.group(3)

    if second_value is not None:

        value = max(
            first_value,
            float(second_value)
        )

    else:

        value = first_value

    return convert_to_minutes(
        value,
        unit
    )


# =========================================
# IDENTIFY ALTERNATIVE DURATIONS
# =========================================

def is_alternative_connector(connector):

    connector = connector.strip()

    # Examples:
    # 8 hours or 8 hours
    # 1 hour or 90 minutes
    # 20 minutes to 30 minutes

    return bool(

        re.fullmatch(
            r"[\s,]*(?:or|to|[-–—])"
            r"[\s,]*(?:about\s+|"
            r"approximately\s+|"
            r"at least\s+|"
            r"up to\s+)?",
            connector
        )

    )


# =========================================
# IDENTIFY COMPOUND DURATIONS
# =========================================

def is_compound_connector(
    connector,
    previous_unit,
    current_unit
):

    connector = connector.strip()

    # Example:
    # 1 hour and 30 minutes
    # 1 hour 30 minutes

    if connector not in ("", "and", ","):
        return False

    previous_unit = previous_unit.lower()

    current_unit = current_unit.lower()

    previous_factor = convert_to_minutes(
        1,
        previous_unit
    )

    current_factor = convert_to_minutes(
        1,
        current_unit
    )

    return previous_factor > current_factor


# =========================================
# EXTRACT DURATIONS FROM ONE ACTION
# =========================================

def extract_action_durations(action):

    matches = list(
        TIME_PATTERN.finditer(action)
    )

    if not matches:
        return []

    durations = []

    current_total = None

    alternative_total = None

    previous_match = None

    for match in matches:

        if is_excluded_duration(
            action,
            match
        ):

            if current_total is not None:

                durations.append(
                    max(
                        current_total,
                        alternative_total or 0
                    )
                )

            current_total = None
            alternative_total = None
            previous_match = None

            continue

        minutes = get_match_minutes(match)

        if minutes <= 0:
            continue

        if current_total is None:

            current_total = minutes

            previous_match = match

            continue

        connector = action[
            previous_match.end():match.start()
        ]

        # Alternative durations
        # Example: 8 hours or overnight

        if is_alternative_connector(connector):

            alternative_total = max(
                alternative_total or 0,
                current_total
            )

            current_total = minutes

        # Compound duration
        # Example: 1 hour and 30 minutes

        elif is_compound_connector(
            connector,
            previous_match.group(3),
            match.group(3)
        ):

            current_total += minutes

        # Independent duration

        else:

            durations.append(
                max(
                    current_total,
                    alternative_total or 0
                )
            )

            current_total = minutes

            alternative_total = None

        previous_match = match

    if current_total is not None:

        durations.append(
            max(
                current_total,
                alternative_total or 0
            )
        )

    return durations


# =========================================
# SIMULTANEOUS ACTIONS
# =========================================

def is_parallel_action(action):

    return bool(

        re.match(
            r"^\s*(?:meanwhile|"
            r"in the meantime|"
            r"at the same time|"
            r"simultaneously)\b",
            action
        )

    )


# =========================================
# EXTRACT RELEVANT DURATIONS
# =========================================

def extract_durations(instructions):

    if not isinstance(instructions, str):
        return []

    if not instructions.strip():
        return []

    text = normalize_time_text(
        instructions
    )

    text = remove_optional_notes(text)

    sentences = split_instructions(text)

    durations = []

    for sentence in sentences:

        actions = split_actions(sentence)

        for action in actions:

            action_durations = (
                extract_action_durations(action)
            )

            if not action_durations:
                continue

            # Explicitly simultaneous actions.
            # Approximate overlap with the previous step.

            if is_parallel_action(action) and durations:

                parallel_time = sum(
                    action_durations
                )

                durations[-1] = max(
                    durations[-1],
                    parallel_time
                )

            else:

                durations.extend(
                    action_durations
                )

    return durations


# =========================================
# ESTIMATE TOTAL PREPARATION TIME
# =========================================

def estimate_preparation_time(instructions):

    durations = extract_durations(
        instructions
    )

    if not durations:
        return None

    total_minutes = sum(durations)

    if total_minutes <= 0:
        return None

    return math.ceil(total_minutes)


# =========================================
# FORMAT TIME FOR USER INTERFACE
# =========================================

def format_preparation_time(minutes):

    if minutes is None:
        return "Time unavailable"

    try:

        if not math.isfinite(float(minutes)):
            return "Time unavailable"

        minutes = math.ceil(float(minutes))

    except (
        ValueError,
        TypeError,
        OverflowError
    ):

        return "Time unavailable"

    if minutes <= 0:
        return "Time unavailable"

    days, remaining_minutes = divmod(
        minutes,
        1440
    )

    hours, remaining_minutes = divmod(
        remaining_minutes,
        60
    )

    parts = []

    if days:
        parts.append(f"{days} d")

    if hours:
        parts.append(f"{hours} h")

    if remaining_minutes:
        parts.append(
            f"{remaining_minutes} min"
        )

    return " ".join(parts)


# =========================================
# COMPATIBILITY ALIASES
# =========================================

def estimate_time(instructions):

    return estimate_preparation_time(
        instructions
    )


def format_time(minutes):

    return format_preparation_time(
        minutes
    )


# =========================================
# AUTOMATED TESTS
# =========================================

if __name__ == "__main__":

    tests = [

        (
            "Cook for 15 minutes.",
            15
        ),

        (
            "Bake for 20-30 minutes.",
            30
        ),

        (
            "Cook for 10 minutes. Bake for 20 minutes.",
            30
        ),

        (
            "Refrigerate until cold, at least "
            "8 hours or overnight.",
            480
        ),

        (
            "Refrigerate at least 2 hours. "
            "(Can be prepared 1 day ahead. "
            "Cover with cake dome and keep refrigerated.)",
            120
        ),

        (
            "Cook for 20 minutes or 30 minutes.",
            30
        ),

        (
            "Cook for 1 hour or 90 minutes.",
            90
        ),

        (
            "Bake for 1 hour and 30 minutes.",
            90
        ),

        (
            "Bake for 1 hour 30 minutes.",
            90
        ),

        (
            "Bake for 1 hour and 30 minutes "
            "or 2 hours.",
            120
        ),

        (
            "Bake for 30 minutes. "
            "Store in the fridge for 5 days.",
            30
        ),

        (
            "Bake for 25 minutes and consume "
            "within 3 days.",
            25
        ),

        (
            "Cook for 20 minutes. "
            "Best eaten within 24 hours.",
            20
        ),

        (
            "Refrigerate for 30 minutes before serving.",
            30
        ),

        (
            "Refrigerate for up to 5 days.",
            None
        ),

        (
            "Marinate for 2 hours. "
            "Cook for 20 minutes.",
            140
        ),

        (
            "Freeze for 4 hours until firm.",
            240
        ),

        (
            "Can be frozen for up to 3 months.",
            None
        ),

        (
            "Let the dough rest for half an hour.",
            30
        ),

        (
            "Bake for 1½ hours.",
            90
        ),

        (
            "Bake for 1 1/2 hours.",
            90
        ),

        (
            "Cook for twenty-five minutes.",
            25
        ),

        (
            "Cook for forty-five minutes.",
            45
        ),

        (
            "Refrigerate overnight before baking. "
            "Bake for 30 minutes.",
            510
        ),

        (
            "Bake for 25 minutes. "
            "Leftovers will keep for 4 days.",
            25
        ),

        (
            "Cook for 20 minutes. "
            "Can be made 2 days ahead.",
            20
        ),

        (
            "Bake for 40 minutes. "
            "Best served within 2 hours.",
            40
        ),

        (
            "Allow to cool for 15 minutes.",
            15
        ),

        (
            "Ferment for 2 days.",
            2880
        ),

        (
            "Bake until golden brown.",
            None
        ),

        (
            "Bake for 30 minutes. "
            "Meanwhile, prepare the sauce "
            "for 15 minutes.",
            30
        ),

        (
            "Bake for 20 minutes. "
            "Meanwhile, cook the sauce "
            "for 30 minutes.",
            30
        ),

        (
            "Whisk for 5 minutes. "
            "Refrigerate until cold, "
            "at least 8 hours or overnight. "
            "(Can be made 2 days ahead. "
            "Keep refrigerated.) "
            "Beat for 2 minutes. "
            "Bake for 45 minutes. "
            "Cool for 10 minutes. "
            "(Can be prepared 1 day ahead.) "
            "Let stand for 15 minutes. "
            "Stir for 2 minutes. "
            "Set aside for 10 minutes. "
            "Chill for 30 minutes. "
            "Refrigerate at least 2 hours. "
            "(Can be prepared 1 day ahead.)",
            719
        )

    ]

    passed = 0

    failed = 0

    for instructions, expected in tests:

        result = estimate_preparation_time(
            instructions
        )

        success = result == expected

        if success:
            passed += 1
        else:
            failed += 1

        status = "PASS" if success else "FAIL"

        print("=" * 70)

        print("Status:", status)

        print("Instructions:", instructions)

        print(
            "Extracted durations:",
            extract_durations(instructions)
        )

        print("Expected:", expected)

        print("Result:", result)

        print(
            "Formatted time:",
            format_preparation_time(result)
        )

    print("=" * 70)

    print("TOTAL TESTS:", len(tests))

    print("PASSED:", passed)

    print("FAILED:", failed)

    if failed == 0:

        print("All tests passed successfully!")

    else:

        print("Some tests need attention.")