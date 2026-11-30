from database import get_db_connection


# =========================================
# ADD RECIPE TO FAVORITES
# =========================================

def add_favorite(user_id, recipe_id):

    connection = get_db_connection()

    try:

        connection.execute("""
            INSERT INTO favorites (
                user_id,
                recipe_id
            )
            VALUES (?, ?)
            ON CONFLICT(user_id, recipe_id)
            DO NOTHING
        """, (user_id, recipe_id))

        connection.commit()

    finally:

        connection.close()


# =========================================
# REMOVE RECIPE FROM FAVORITES
# =========================================

def remove_favorite(user_id, recipe_id):

    connection = get_db_connection()

    try:

        connection.execute("""
            DELETE FROM favorites
            WHERE user_id = ?
            AND recipe_id = ?
        """, (user_id, recipe_id))

        connection.commit()

    finally:

        connection.close()


# =========================================
# CHECK IF RECIPE IS A FAVORITE
# =========================================

def is_favorite(user_id, recipe_id):

    connection = get_db_connection()

    try:

        result = connection.execute("""
            SELECT 1
            FROM favorites
            WHERE user_id = ?
            AND recipe_id = ?
        """, (user_id, recipe_id)).fetchone()

        return result is not None

    finally:

        connection.close()


# =========================================
# GET ALL USER FAVORITES
# =========================================

def get_user_favorites(user_id):

    connection = get_db_connection()

    try:

        results = connection.execute("""
            SELECT recipe_id, created_at
            FROM favorites
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC
        """, (user_id,)).fetchall()

        return [dict(row) for row in results]

    finally:

        connection.close()


# =========================================
# COUNT USER FAVORITES
# =========================================

def get_favorites_count(user_id):

    connection = get_db_connection()

    try:

        result = connection.execute("""
            SELECT COUNT(*) AS total
            FROM favorites
            WHERE user_id = ?
        """, (user_id,)).fetchone()

        return result["total"]

    finally:

        connection.close()