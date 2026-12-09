import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
    db_path: str = os.getenv("DB_PATH", "data/sample_analytics.db")
    max_retries: int = int(os.getenv("MAX_RETRIES", "3"))


settings = Settings()
