import argparse
import json
from pathlib import Path
from src.agent import SQLAnalystAgent
from src.config import settings


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-Agent SQL Analyst CLI")
    parser.add_argument("question", nargs="?", default="", help="Analytics question in plain English")
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Run a set of sample analytics questions against the sample database",
    )
    parser.add_argument("--db", default=settings.db_path, help="Path to SQLite database")
    args = parser.parse_args()

    agent = SQLAnalystAgent(db_path=Path(args.db))

    if args.sample or not args.question.strip():
        questions = [
            "What is the total completed order amount by customer region?",
            "Which customers have completed orders above 100000?",
            "How many cancelled orders exist?",
        ]
    else:
        questions = [args.question.strip()]

    for q in questions:
        outcome = agent.ask(q)
        print("\n----------------------------------------")
        print(f"Question : {outcome['question']}")
        print(f"SQL      : {outcome['sql']}")
        print(f"Attempts : {outcome['attempts']} | Latency: {outcome['latency_ms']} ms")
        if outcome["error"]:
            print(f"Error    : {outcome['error']}")
        else:
            print(f"Summary  : {outcome['summary']}")
            print("Rows     :", json.dumps(outcome["rows"], indent=2))


if __name__ == "__main__":
    main()
