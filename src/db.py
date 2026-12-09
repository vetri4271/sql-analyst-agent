import re
import sqlite3
from pathlib import Path

FORBIDDEN_SQL = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|CREATE|REPLACE|ATTACH|DETACH|PRAGMA)\b",
    re.IGNORECASE,
)


def init_sample_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS customers (
                customer_id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                region TEXT NOT NULL,
                tier TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS orders (
                order_id INTEGER PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                order_date TEXT NOT NULL,
                amount REAL NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
            );

            DELETE FROM orders;
            DELETE FROM customers;

            INSERT INTO customers VALUES
                (1, 'Aarav Nair', 'South', 'Enterprise'),
                (2, 'Meera Krishnan', 'South', 'Growth'),
                (3, 'Rohan Kulkarni', 'West', 'Enterprise'),
                (4, 'Ananya Sen', 'East', 'Starter');

            INSERT INTO orders VALUES
                (101, 1, '2026-08-10', 125000.0, 'completed'),
                (102, 1, '2026-09-14', 84000.0, 'completed'),
                (103, 2, '2026-09-20', 42000.0, 'completed'),
                (104, 3, '2026-10-02', 190000.0, 'completed'),
                (105, 4, '2026-10-18', 18000.0, 'cancelled');
            """
        )


def get_schema_ddl(db_path: Path) -> str:
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND sql IS NOT NULL ORDER BY name;"
        ).fetchall()
    return "\n\n".join(row[0] for row in rows)


def is_safe_read_only_sql(sql: str) -> tuple[bool, str]:
    cleaned = sql.strip()
    if not cleaned:
        return False, "Empty SQL query."
    if FORBIDDEN_SQL.search(cleaned):
        return False, "Query contains forbidden write or DDL keywords."
    statements = [s.strip() for s in cleaned.split(";") if s.strip()]
    if len(statements) != 1:
        return False, "Only a single SELECT or WITH query is allowed."
    first_word = statements[0].split()[0].upper()
    if first_word not in {"SELECT", "WITH"}:
        return False, "Query must start with SELECT or WITH."
    return True, ""


def execute_read_only_sql(db_path: Path, sql: str) -> dict:
    safe, reason = is_safe_read_only_sql(sql)
    if not safe:
        return {"ok": False, "error": reason, "columns": [], "rows": []}

    try:
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(sql)
            rows = [dict(r) for r in cursor.fetchall()]
            columns = list(rows[0].keys()) if rows else []
            return {"ok": True, "error": "", "columns": columns, "rows": rows}
    except sqlite3.Error as exc:
        return {"ok": False, "error": str(exc), "columns": [], "rows": []}
