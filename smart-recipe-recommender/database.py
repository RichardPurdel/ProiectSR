import sqlite3

from pathlib import Path


# 1. Configurarea bazei de date

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "instance" / "recipes.db"


# 2. Conectarea la baza de date

def get_db_connection():

    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    connection = sqlite3.connect(DB_PATH)

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# 3. Initializarea bazei de date

def init_db():

    connection = get_db_connection()

    connection.executescript("""

        CREATE TABLE IF NOT EXISTS users (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            username TEXT NOT NULL UNIQUE,

            email TEXT NOT NULL UNIQUE,

            password_hash TEXT NOT NULL,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP

        );


        CREATE TABLE IF NOT EXISTS ratings (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            recipe_id INTEGER NOT NULL,

            rating INTEGER NOT NULL
                CHECK(rating BETWEEN 1 AND 5),

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(user_id)
                REFERENCES users(id)
                ON DELETE CASCADE,

            UNIQUE(user_id, recipe_id)

        );


        CREATE TABLE IF NOT EXISTS favorites (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            recipe_id INTEGER NOT NULL,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(user_id)
                REFERENCES users(id)
                ON DELETE CASCADE,

            UNIQUE(user_id, recipe_id)

        );


        CREATE TABLE IF NOT EXISTS search_history (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            ingredients TEXT NOT NULL,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(user_id)
                REFERENCES users(id)
                ON DELETE CASCADE

        );


        CREATE TABLE IF NOT EXISTS user_preferences (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            preference TEXT NOT NULL,

            value TEXT NOT NULL,

            FOREIGN KEY(user_id)
                REFERENCES users(id)
                ON DELETE CASCADE,

            UNIQUE(user_id, preference, value)

        );

    """)

    connection.commit()

    connection.close()

    print("Baza de date a fost initializata cu succes.")


# 4. Testarea bazei de date

if __name__ == "__main__":

    init_db()

    connection = get_db_connection()

    tables = connection.execute("""

        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name NOT LIKE 'sqlite_%'

    """).fetchall()

    print("\nTabele existente:")

    for table in tables:

        print("-", table["name"])

    connection.close()