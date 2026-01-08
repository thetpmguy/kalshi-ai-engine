from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime

class Question(BaseModel):
    """User's natural language question"""
    text: str
    timestamp: datetime = datetime.now()
    user_id: Optional[str] = None

class MarketMatch(BaseModel):
    """A market that matches a user's question"""
    ticker: str
    title: str
    relevance_score: float
    current_probability: float
    volume_24h: Optional[float] = None
    liquidity_score: Optional[float] = None
    subtitle: Optional[str] = None

class MarketAnalysis(BaseModel):
    """Analysis of a market's depth, liquidity, and confidence"""
    ticker: str
    current_price: float
    probability: float
    volume_24h: float
    bid_ask_spread: float
    order_book_depth: Dict[str, float]
    price_momentum: str  # "rising", "falling", "stable"
    volatility: float
    confidence_band: str  # "high", "medium", "low"

