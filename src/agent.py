import re
import time
from pathlib import Path
from groq import Groq
from src.config import settings
from src.db import execute_read_only_sql, get_schema_ddl, init_sample_db


def extract_sql(raw_text: str) -> str:
    fenced = re.search(r"```(?:sql)?\s*(.*?)```", raw_text, re.DOTALL | re.IGNORECASE)
    sql = fenced.group(1) if fenced else raw_text
    return sql.strip()


class SQLAnalystAgent:
    def __init__(
        self,
        db_path: Path,
        api_key: str = settings.groq_api_key,
        model: str = settings.llm_model,
        max_retries: int = settings.max_retries,
    ):
        if not api_key:
            raise RuntimeError("GROQ_API_KEY is missing. Set it in .env or environment variables.")
        self.client = Groq(api_key=api_key)
        self.db_path = Path(db_path)
        self.model = model
        self.max_retries = max(1, max_retries)
        init_sample_db(self.db_path)
        self.schema = get_schema_ddl(self.db_path)

    def _generate_sql(self, question: str, previous_sql: str = "", error_msg: str = "") -> str:
        feedback = ""
        if previous_sql and error_msg:
            feedback = (
                f"\nPrevious SQL:\n{previous_sql}\n"
                f"Execution Error:\n{error_msg}\n"
                "Fix the SQL query using only the columns and tables in the schema."
            )

        prompt = (
            "Write a single read-only SQLite SELECT query to answer the user's question.\n"
            f"Schema:\n{self.schema}\n{feedback}\n"
            f"Question: {question}\n"
            "Return only the SQL query."
        )
        res = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
            max_tokens=300,
        )
        return extract_sql(res.choices[0].message.content or "")

    def _summarize_rows(self, question: str, sql: str, rows: list[dict]) -> str:
        if not rows:
            return "No matching records were found for this query."

        preview_rows = rows[:20]
        prompt = (
            "Summarize the query results concisely in 1-2 factual sentences based ONLY on the rows.\n"
            f"Question: {question}\n"
            f"SQL: {sql}\n"
            f"Rows: {preview_rows}"
        )
        res = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=150,
        )
        text = res.choices[0].message.content
        return text.strip() if text else f"Returned {len(rows)} row(s)."

    def ask(self, question: str) -> dict:
        if not question or not question.strip():
            return {
                "question": question,
                "sql": "",
                "attempts": 0,
                "latency_ms": 0.0,
                "error": "Question cannot be empty.",
                "rows": [],
                "summary": "",
            }

        t0 = time.perf_counter()
        last_sql = ""
        last_error = ""

        for attempt in range(1, self.max_retries + 1):
            sql = self._generate_sql(question.strip(), last_sql, last_error)
            result = execute_read_only_sql(self.db_path, sql)
            last_sql = sql

            if result["ok"]:
                latency_ms = round((time.perf_counter() - t0) * 1000, 2)
                summary = self._summarize_rows(question.strip(), sql, result["rows"])
                return {
                    "question": question.strip(),
                    "sql": sql,
                    "attempts": attempt,
                    "latency_ms": latency_ms,
                    "error": "",
                    "rows": result["rows"],
                    "summary": summary,
                }

            last_error = result["error"]

        latency_ms = round((time.perf_counter() - t0) * 1000, 2)
        return {
            "question": question.strip(),
            "sql": last_sql,
            "attempts": self.max_retries,
            "latency_ms": latency_ms,
            "error": last_error,
            "rows": [],
            "summary": "",
        }
