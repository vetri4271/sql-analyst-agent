from pathlib import Path
from unittest.mock import MagicMock, patch
from src.agent import SQLAnalystAgent, extract_sql
from src.db import execute_read_only_sql, init_sample_db, is_safe_read_only_sql


def test_extract_sql_strips_markdown_fences():
    raw = "Here is the query:\n```sql\nSELECT * FROM customers;\n```"
    assert extract_sql(raw) == "SELECT * FROM customers;"


def test_guardrails_block_destructive_and_multi_statement_sql():
    ok_drop, _ = is_safe_read_only_sql("DROP TABLE orders;")
    assert not ok_drop

    ok_delete, _ = is_safe_read_only_sql("DELETE FROM customers WHERE customer_id = 1;")
    assert not ok_delete

    ok_multi, _ = is_safe_read_only_sql("SELECT 1; SELECT 2;")
    assert not ok_multi

    ok_select, reason = is_safe_read_only_sql("SELECT name, region FROM customers WHERE tier = 'Enterprise';")
    assert ok_select
    assert reason == ""


def test_execute_read_only_sql_queries_sample_db(tmp_path: Path):
    db_file = tmp_path / "test_analytics.db"
    init_sample_db(db_file)
    res = execute_read_only_sql(
        db_file,
        "SELECT region, SUM(amount) AS total_completed FROM orders o JOIN customers c ON o.customer_id = c.customer_id WHERE o.status = 'completed' GROUP BY region ORDER BY region;",
    )
    assert res["ok"] is True
    assert len(res["rows"]) == 2
    assert res["rows"][0]["region"] == "South"
    assert res["rows"][0]["total_completed"] == 251000.0


def test_agent_self_correction_retry_loop(tmp_path: Path):
    db_file = tmp_path / "retry_test.db"
    mock_client = MagicMock()

    # Attempt 1: bad column name -> SQLite error
    # Attempt 2: valid SQL query
    # Attempt 3: summary text
    mock_client.chat.completions.create.side_effect = [
        MagicMock(choices=[MagicMock(message=MagicMock(content="SELECT bad_col FROM customers;"))]),
        MagicMock(choices=[MagicMock(message=MagicMock(content="SELECT COUNT(*) AS total_customers FROM customers;"))]),
        MagicMock(choices=[MagicMock(message=MagicMock(content="There are 4 customers in the database."))]),
    ]

    with patch("src.agent.Groq", return_value=mock_client):
        agent = SQLAnalystAgent(db_path=db_file, api_key="test-key", max_retries=3)
        outcome = agent.ask("How many customers are there?")
        assert outcome["error"] == ""
        assert outcome["attempts"] == 2
        assert outcome["rows"] == [{"total_customers": 4}]
        assert "4 customers" in outcome["summary"]
