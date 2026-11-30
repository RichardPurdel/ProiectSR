from database import get_db_connection


DIETARY_OPTIONS = (
    "No preference",
    "Vegetarian",
    "Vegan",
    "Pescatarian"
)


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
            "preferred_ingredients": [],
            "excluded_ingredients": []
        }

        for row in results:

            preference = row["preference"]

            value = row["value"]

            if preference == "diet":

                preferences["diet"] = value

            elif preference in (
                "preferred_ingredients",
                "excluded_ingredients"
            ):

                preferences[preference].append(value)

        return preferences

    finally:

        connection.close()


# =========================================
# SAVE USER PREFERENCES
# =========================================

def save_user_preferences(
    user_id,
    diet,
    preferred_ingredients,
    excluded_ingredients
):

    if diet not in DIETARY_OPTIONS:

        raise ValueError(
            "Invalid dietary preference."
        )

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

    if any(len(value) > 100 for value in preferred + excluded):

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

        connection.execute("""
            DELETE FROM user_preferences
            WHERE user_id = ?
            AND preference IN (
                'diet',
                'preferred_ingredients',
                'excluded_ingredients'
            )
        """, (user_id,))

        rows = [
            (user_id, "diet", diet)
        ]

        for ingredient in preferred:

            rows.append((
                user_id,
                "preferred_ingredients",
                ingredient
            ))

        for ingredient in excluded:

            rows.append((
                user_id,
                "excluded_ingredients",
                ingredient
            ))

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