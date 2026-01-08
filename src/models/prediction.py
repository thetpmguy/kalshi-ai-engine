from pydantic import BaseModel
from typing import List, Optional
from enum import Enum
from datetime import datetime

class ConfidenceLevel(str, Enum):
    """Confidence level in the prediction"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

class Driver(BaseModel):
    """A factor driving the probability"""
    factor: str
    impact: str  # "positive", "negative", "neutral"
    explanation: str

class AlternativeOutcome(BaseModel):
    """Alternative scenario and its probability"""
    scenario: str
    probability: float
    conditions: List[str]

class DecisionResponse(BaseModel):
    """Complete response to a user's question"""
    question: str
    probability: float
    confidence: ConfidenceLevel
    explanation: str
    key_drivers: List[Driver]
    market_evidence: str
    alternative_outcomes: List[AlternativeOutcome]
    what_would_change: List[str]
    related_markets: List[str]
    timestamp: datetime
    # Market information
    market_ticker: Optional[str] = None
    market_title: Optional[str] = None
    kalshi_market_url: Optional[str] = None  # Direct link to view/trade on Kalshi
    yes_probability: Optional[float] = None  # YES probability (0-1)
    no_probability: Optional[float] = None   # NO probability (0-1)

