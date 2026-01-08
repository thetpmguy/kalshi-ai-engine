import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

load_dotenv()

class Settings(BaseSettings):
    # Kalshi API (Public endpoints - no auth needed for market data)
    # Try general API first, fallback to elections API
    kalshi_base_url: str = "https://api.cx.kalshi.com/trade-api/v2"
    
    # OpenAI (Required)
    openai_api_key: str
    openai_model: str = "gpt-4-turbo-preview"
    
    # App Configuration
    app_name: str = "Kalshi Decision Confidence Engine"
    debug: bool = False
    
    class Config:
        env_file = ".env"

settings = Settings()

