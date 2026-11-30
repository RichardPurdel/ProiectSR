from database import get_db_connection


# =========================================
# SAVE SEARCH
# =========================================

def save_search(user_id, ingredients):

    ingredients = ingredients.strip()

    if not ingredients:
        return

    connection = get_db_connection()

    try:

        connection.execute("""
            INSERT INTO search_history (
                user_id,
                ingredients
            )
            VALUES (?, ?)
        """, (user_id, ingredients))

        connection.commit()

    finally:

        connection.close()


# =========================================
# GET USER SEARCH HISTORY
# =========================================

def get_user_search_history(user_id):

    connection = get_db_connection()

    try:

        results = connection.execute("""
            SELECT
                id,
                ingredients,
                created_at
            FROM search_history
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC
        """, (user_id,)).fetchall()

        return [dict(row) for row in results]

    finally:

        connection.close()


# =========================================
# GET INDIVIDUAL SEARCH
# =========================================

def get_search_by_id(user_id, search_id):

    connection = get_db_connection()

    try:

        result = connection.execute("""
            SELECT
                id,
                ingredients,
                created_at
            FROM search_history
            WHERE user_id = ?
            AND id = ?
        """, (user_id, search_id)).fetchone()

        return dict(result) if result else None

    finally:

        connection.close()


# =========================================
# DELETE INDIVIDUAL SEARCH
# =========================================

def delete_search(user_id, search_id):

    connection = get_db_connection()

    try:

        result = connection.execute("""
            DELETE FROM search_history
            WHERE user_id = ?
            AND id = ?
        """, (user_id, search_id))

        connection.commit()

        return result.rowcount > 0

    finally:

        connection.close()


# =========================================
# CLEAR SEARCH HISTORY
# =========================================

def clear_search_history(user_id):

    connection = get_db_connection()

    try:

        connection.execute("""
            DELETE FROM search_history
            WHERE user_id = ?
        """, (user_id,))

        connection.commit()

    finally:

        connection.close()


# =========================================
# COUNT USER SEARCHES
# =========================================

def get_search_count(user_id):

    connection = get_db_connection()

    try:

        result = connection.execute("""
            SELECT COUNT(*) AS total
            FROM search_history
            WHERE user_id = ?
        """, (user_id,)).fetchone()

        return result["total"]

    finally:

        connection.close()