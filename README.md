# SQL Analyst Agent

I built this project to explore how to make natural-language-to-SQL safe and reliable when querying a relational database. Instead of letting an LLM run arbitrary queries directly, it validates queries against read-only guardrails, feeds SQL errors back for bounded self-correction retries, and logs attempt counts and latency.

## How It Works

1. **Database & Schema Setup (`src/db.py`):** Initializes a sample SQLite analytics database (`customers` and `orders`) and reads table DDL definitions.
2. **Read-Only Guardrails (`src/db.py`):** Rejects empty queries, multiple statements, non-`SELECT`/`WITH` statements, and destructive or DDL keywords (`DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `TRUNCATE`, `CREATE`, `REPLACE`, `ATTACH`, `DETACH`, `PRAGMA`) before running anything against SQLite.
3. **Self-Correction Loop & Summary (`src/agent.py`):** Generates SQL from the schema and user question, executes it safely, retries with error feedback up to `MAX_RETRIES` if execution fails, and summarizes returned rows.
4. **CLI (`src/cli.py`):** Runs single questions or sample queries and prints the generated SQL, attempt count, latency, summary, and result rows.

## Folder Layout

```text
sql-analyst-agent/
├── data/
│   └── .gitkeep
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── db.py
│   ├── agent.py
│   └── cli.py
├── tests/
│   └── test_guardrails.py
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## Getting Started

1. **Create a virtual environment and install dependencies:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure your API key:**
   ```bash
   cp .env.example .env
   ```
   Then set `GROQ_API_KEY` inside `.env`.

3. **Run unit tests:**
   ```bash
   pytest
   ```

4. **Run the CLI with sample questions or your own question:**
   ```bash
   python -m src.cli --sample
   python -m src.cli "What is the total completed order amount by customer region?"
   ```

## Next Steps

* Add schema pruning for larger multi-table databases so only relevant tables are included in the prompt.
* Containerize the service and deploy to AWS alongside `hybrid-rag-eval`.
