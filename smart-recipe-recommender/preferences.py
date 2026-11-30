from database import get_db_connection


# =========================================
# AVAILABLE OPTIONS
# =========================================

DIETARY_OPTIONS = (
    "No preference",
    "Vegetarian",
    "Vegan",
    "Pescatarian",
    "Lactose-free"
)

CUISINE_OPTIONS = (
    "Italian",
    "Romanian",
    "French",
    "Asian",
    "Mexican",
    "Mediterranean",
    "Indian",
    "American"
)

EXPERIENCE_OPTIONS = (
    "No preference",
    "Beginner",
    "Intermediate",
    "Advanced"
)

TIME_OPTIONS = (
    "any",
    "15",
    "30",
    "60",
    "120"
)


# =========================================
# PARSE INGREDIENT PREFERENCES
# =========================================

def parse_preferences(text):

    values = []

    for value in text.split(","):

        value = value.strip().lower()

        if value and value not in values:
            values.append(value)

    return values


# =========================================
# GET USER PREFERENCES
# =========================================

def get_user_preferences(user_id):

    connection = get_db_connection()

    try:

        results = connection.execute("""
            SELECT preference, value
            FROM user_preferences
            WHERE user_id = ?
            ORDER BY id
        """, (user_id,)).fetchall()

        preferences = {
            "diet": "No preference",
            "cuisines": [],
            "preferred_ingredients": [],
            "excluded_ingredients": [],
            "experience": "No preference",
            "max_time": "any",
            "onboarding_status": "pending"
        }

        for row in results:

            preference = row["preference"]
            value = row["value"]

            if preference in (
                "diet",
                "experience",
                "max_time",
                "onboarding_status"
            ):

                preferences[preference] = value

            elif preference in (
                "cuisines",
                "preferred_ingredients",
                "excluded_ingredients"
            ):

                preferences[preference].append(value)

        return preferences

    finally:

        connection.close()


# =========================================
# CHECK ONBOARDING STATUS
# =========================================

def has_completed_onboarding(user_id):

    preferences = get_user_preferences(user_id)

    return preferences["onboarding_status"] in (
        "completed",
        "skipped"
    )


# =========================================
# SAVE USER PREFERENCES
# =========================================

def save_user_preferences(
    user_id,
    diet,
    preferred_ingredients,
    excluded_ingredients,
    cuisines=None,
    experience="No preference",
    max_time="any"
):

    if cuisines is None:
        cuisines = []

    cuisines = list(dict.fromkeys(cuisines))

    max_time = str(max_time)

    # Validate dietary preference

    if diet not in DIETARY_OPTIONS:

        raise ValueError(
            "Invalid dietary preference."
        )

    # Validate cuisines

    if any(
        cuisine not in CUISINE_OPTIONS
        for cuisine in cuisines
    ):

        raise ValueError(
            "Invalid cuisine preference."
        )

    # Validate experience

    if experience not in EXPERIENCE_OPTIONS:

        raise ValueError(
            "Invalid cooking experience."
        )

    # Validate available time

    if max_time not in TIME_OPTIONS:

        raise ValueError(
            "Invalid preparation time."
        )

    # Parse ingredients

    preferred = parse_preferences(
        preferred_ingredients
    )

    excluded = parse_preferences(
        excluded_ingredients
    )

    if len(preferred) > 50 or len(excluded) > 50:

        raise ValueError(
            "You can enter up to 50 ingredients per category."
        )

    if any(
        len(value) > 100
        for value in preferred + excluded
    ):

        raise ValueError(
            "Each ingredient must have at most 100 characters."
        )

    conflicts = set(preferred) & set(excluded)

    if conflicts:

        raise ValueError(
            "An ingredient cannot be both preferred and excluded: "
            + ", ".join(sorted(conflicts))
        )

    connection = get_db_connection()

    try:

        # Remove previously saved preferences

        connection.execute("""
            DELETE FROM user_preferences
            WHERE user_id = ?
            AND preference IN (
                'diet',
                'cuisines',
                'preferred_ingredients',
                'excluded_ingredients',
                'experience',
                'max_time',
                'onboarding_status'
            )
        """, (user_id,))

        # Single-value preferences

        rows = [
            (user_id, "diet", diet),
            (user_id, "experience", experience),
            (user_id, "max_time", max_time),
            (user_id, "onboarding_status", "completed")
        ]

        # Preferred cuisines

        for cuisine in cuisines:

            rows.append((
                user_id,
                "cuisines",
                cuisine
            ))

        # Preferred ingredients

        for ingredient in preferred:

            rows.append((
                user_id,
                "preferred_ingredients",
                ingredient
            ))

        # Excluded ingredients

        for ingredient in excluded:

            rows.append((
                user_id,
                "excluded_ingredients",
                ingredient
            ))

        # Save all preferences

        connection.executemany("""
            INSERT INTO user_preferences (
                user_id,
                preference,
                value
            )
            VALUES (?, ?, ?)
        """, rows)

        connection.commit()

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


# =========================================
# SKIP ONBOARDING
# =========================================

def skip_onboarding(user_id):

    connection = get_db_connection()

    try:

        connection.execute("""
            DELETE FROM user_preferences
            WHERE user_id = ?
            AND preference = 'onboarding_status'
        """, (user_id,))

        connection.execute("""
            INSERT INTO user_preferences (
                user_id,
                preference,
                value
            )
            VALUES (?, ?, ?)
        """, (
            user_id,
            "onboarding_status",
            "skipped"
        ))

        connection.commit()

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()