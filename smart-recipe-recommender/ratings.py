from database import get_db_connection

def save_rating(user_id, recipe_id, rating):

    if rating not in range(1, 6):
        raise ValueError("Rating must be between 1 and 5.")

    connection = get_db_connection()

    try:

        connection.execute("""
            INSERT INTO ratings (user_id, recipe_id, rating)
            VALUES (?, ?, ?)

            ON CONFLICT(user_id, recipe_id)
            DO UPDATE SET
                rating = excluded.rating
        """, (user_id, recipe_id, rating))

        connection.commit()

    finally:

        connection.close()


# 2. Obtinerea ratingului unui utilizator

def get_user_rating(user_id, recipe_id):

    connection = get_db_connection()

    try:

        result = connection.execute("""
            SELECT rating
            FROM ratings
            WHERE user_id = ? AND recipe_id = ?
        """, (user_id, recipe_id)).fetchone()

        return result["rating"] if result else None

    finally:

        connection.close()


# 3. Eliminarea unui rating

def delete_rating(user_id, recipe_id):

    connection = get_db_connection()

    try:

        connection.execute("""
            DELETE FROM ratings
            WHERE user_id = ? AND recipe_id = ?
        """, (user_id, recipe_id))

        connection.commit()

    finally:

        connection.close()


# 4. Calcularea ratingului mediu

def get_recipe_rating(recipe_id):

    connection = get_db_connection()

    try:

        result = connection.execute("""
            SELECT
                AVG(rating) AS average_rating,
                COUNT(*) AS rating_count
            FROM ratings
            WHERE recipe_id = ?
        """, (recipe_id,)).fetchone()

        return {
            "average_rating": round(
                result["average_rating"] or 0, 2
            ),
            "rating_count": result["rating_count"]
        }

    finally:

        connection.close()


# 5. Obtinerea tuturor ratingurilor unui utilizator

def get_user_ratings(user_id):

    connection = get_db_connection()

    try:

        results = connection.execute("""
            SELECT recipe_id, rating, created_at
            FROM ratings
            WHERE user_id = ?
            ORDER BY created_at DESC
        """, (user_id,)).fetchall()

        return [dict(row) for row in results]

    finally:

        connection.close()


# 6. Obtinerea tuturor ratingurilor pentru KNN si SVD

def get_all_ratings():

    connection = get_db_connection()

    try:

        results = connection.execute("""
            SELECT user_id, recipe_id, rating
            FROM ratings
        """).fetchall()

        return [dict(row) for row in results]

    finally:

        connection.close()
        
def get_all_ratings():

    connection = get_db_connection()

    try:

        results = connection.execute("""
            SELECT
                user_id,
                recipe_id,
                rating
            FROM ratings
        """).fetchall()

        return [dict(row) for row in results]

    finally:

        connection.close()