import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    bot_token: str
    gemini_api_key: str
    gemini_model: str
    database_path: str
    company_knowledge_path: str


def get_config() -> Config:
    bot_token = os.getenv("BOT_TOKEN")
    gemini_api_key = os.getenv("GEMINI_API_KEY")

    if not bot_token:
        raise ValueError(" BOT_TOKEN is missing in .env")

    if not gemini_api_key:
        raise ValueError("GEMINI_API_KEY is missing in .env")

    return Config(
        bot_token=bot_token, 
        gemini_api_key=gemini_api_key,
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-1.5-flash"),
        database_path=os.getenv("DATABASE_PATH", "data/bot.db"),
        company_knowledge_path=os.getenv("COMPANY_KNOWLEDGE_PATH", "data/company.md"),
    )