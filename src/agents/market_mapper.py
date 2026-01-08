from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from typing import List
import json
import logging

from src.models.question import MarketMatch
from src.utils.market_data_aggregator import MarketDataAggregator
from src.utils.config import settings

logger = logging.getLogger(__name__)

class MarketMapperAgent:
    """Maps natural language questions to relevant Kalshi markets"""
    
    def __init__(self):
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=0,
            api_key=settings.openai_api_key
        )
        self.market_aggregator = MarketDataAggregator()
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert at mapping natural language questions to prediction markets.

Given a user question and a list of available markets, identify the most relevant markets.
Consider:
- Exact matches (same event, same timeframe)
- Related markets (broader/narrower scopes)
- Alternative phrasings
- Partial matches (if question mentions "Fed rates", look for markets about Federal Reserve, interest rates, etc.)

IMPORTANT: You MUST return at least 1 match if there are any markets available, even if the match is not perfect.
Only return an empty array if there are truly NO relevant markets at all.

Return the top 3 most relevant markets with relevance scores (0-1, where 1 is perfect match).
For each market, provide:
- ticker: The market ticker (exact string from the market data)
- title: The market title (exact string from the market data)
- relevance_score: How well it matches (0.0 to 1.0)
- current_probability: The current market probability (0.0 to 1.0)

Return as a JSON array. If you find ANY potentially relevant markets, return them with lower relevance scores rather than an empty array."""),
            ("human", """Question: {question}

Available markets:
{markets}

Return JSON array of top matches (at least 1 if any market seems related). Structure:
[
  {{
    "ticker": "exact_ticker_string",
    "title": "exact_title_string",
    "relevance_score": 0.0-1.0,
    "current_probability": 0.0-1.0
  }}
]""")
        ])
    
    async def map_question_to_markets(self, question: str) -> List[MarketMatch]:
        """
        Map a natural language question to relevant Kalshi markets
        
        Args:
            question: User's question in natural language
            
        Returns:
            List of matching markets with relevance scores
        """
        try:
            # Extract key terms from question to improve search
            question_lower = question.lower()
            search_query = ""
            
            # Build search query from question - prioritize specific terms
            if "az-" in question_lower or "ca-" in question_lower or "tx-" in question_lower or "house race" in question_lower:
                # Extract district (e.g., "AZ-04")
                import re
                district_match = re.search(r'([A-Z]{2})-(\d+)', question, re.IGNORECASE)
                if district_match:
                    state = district_match.group(1).upper()
                    district = district_match.group(2)
                    search_query = f"{state}-{district} house"
                else:
                    search_query = "house race district"
            elif "fed" in question_lower or "federal reserve" in question_lower:
                search_query = "fed rate interest"
            elif "rate" in question_lower:
                search_query = "rate interest"
            elif "election" in question_lower or "senate" in question_lower or "congress" in question_lower:
                search_query = "election"
            else:
                # Use first few significant words
                words = [w for w in question_lower.split() if len(w) > 3][:3]
                search_query = " ".join(words)
            
            # Get available markets from all sources (Kalshi + DFlow)
            logger.info(f"Searching markets with query: '{search_query}' from all available sources...")
            markets = await self.market_aggregator.search_markets(
                query=search_query,
                limit=200,  # Get more markets for better matching
                status="active"  # Try active markets first
            )
            
            # If no active markets, try without status filter
            if not markets or len(markets) < 10:
                logger.info("Trying without status filter...")
                markets = await self.market_aggregator.search_markets(
                    query=search_query,
                    limit=200,
                    status=None
                )
            
            # If still not enough, try broader search
            if not markets or len(markets) < 10:
                logger.info("Trying broader search without query filter...")
                markets = await self.market_aggregator.search_markets(
                    query="",
                    limit=200,
                    status=None
                )
            
            if not markets:
                logger.error("No markets found from any source after multiple attempts")
                # Try one more time with a very broad search (no filters at all)
                logger.info("Attempting final broad search without any filters...")
                try:
                    markets = await self.market_aggregator.search_markets(
                        query="",
                        limit=200,
                        status=None
                    )
                    if markets:
                        logger.info(f"Found {len(markets)} markets in final broad search")
                    else:
                        logger.error("Still no markets found even with broadest search")
                except Exception as e:
                    logger.error(f"Error in final broad search: {e}")
                
                if not markets:
                    return []
            
            logger.info(f"Found {len(markets)} total markets from {len(set(m.get('source', 'unknown') for m in markets))} sources")
            
            # Log sample market titles for debugging
            if markets:
                sample_titles = [m.get("title", "No title")[:50] for m in markets[:5]]
                logger.info(f"Sample market titles: {sample_titles}")
            
            # Prepare market data for LLM - clean and format properly
            market_summaries = []
            for m in markets[:50]:  # Increased to 50 for better matching
                title = m.get("title", "").strip()
                # Clean up malformed titles (sometimes they're concatenated)
                if "," in title and title.startswith("yes "):
                    # Split concatenated titles
                    parts = [p.strip() for p in title.split(",yes ")]
                    title = parts[0].replace("yes ", "") if parts else title
                
                market_summaries.append({
                    "ticker": m.get("ticker", ""),
                    "title": title[:200],  # Limit length
                    "subtitle": m.get("subtitle", "")[:200] if m.get("subtitle") else "",
                    "last_price": m.get("last_price", 0.5),
                    "source": m.get("source", "unknown")
                })
            
            logger.info(f"Prepared {len(market_summaries)} markets for LLM matching")
            logger.info(f"Sample cleaned titles: {[m['title'][:50] for m in market_summaries[:3]]}")
            
            # Use LLM to rank and match
            chain = self.prompt | self.llm
            response = await chain.ainvoke({
                "question": question,
                "markets": json.dumps(market_summaries, indent=2)
            })
            
            logger.info(f"LLM response received: {response.content[:500]}...")
            
            # Parse LLM response
            try:
                # Extract JSON from response
                content = response.content.strip()
                # Remove markdown code blocks if present
                if content.startswith("```"):
                    parts = content.split("```")
                    if len(parts) > 1:
                        content = parts[1]
                        if content.startswith("json"):
                            content = content[4:]
                    content = content.strip()
                
                matches_data = json.loads(content)
                
                # Check if LLM returned empty array
                if not matches_data or len(matches_data) == 0:
                    logger.warning("LLM returned empty array - using keyword fallback")
                    raise ValueError("Empty array from LLM - triggering fallback")
                
                # Convert to MarketMatch objects
                matches = []
                for match_data in matches_data[:3]:  # Top 3
                    # Find original market for additional data
                    original_market = next(
                        (m for m in markets if m.get("ticker") == match_data.get("ticker")),
                        None
                    )
                    
                    if not original_market:
                        logger.warning(f"Could not find original market for ticker: {match_data.get('ticker')}")
                        continue
                    
                    # Clean title
                    title = match_data.get("title", original_market.get("title", ""))
                    if "," in title and title.startswith("yes "):
                        parts = [p.strip() for p in title.split(",yes ")]
                        title = parts[0].replace("yes ", "") if parts else title
                    
                    matches.append(MarketMatch(
                        ticker=match_data.get("ticker", ""),
                        title=title,
                        relevance_score=float(match_data.get("relevance_score", 0.5)),
                        current_probability=float(match_data.get("current_probability", original_market.get("last_price", 0.5))),
                        volume_24h=original_market.get("volume", 0),
                        subtitle=original_market.get("subtitle", "")
                    ))
                
                if matches:
                    logger.info(f"LLM matched {len(matches)} markets successfully")
                    return matches
                else:
                    logger.warning("LLM returned matches but couldn't find original markets - using fallback")
                    raise ValueError("No valid matches found - triggering fallback")
                
            except (json.JSONDecodeError, ValueError, KeyError) as e:
                logger.error(f"Failed to parse LLM response as JSON: {e}")
                logger.debug(f"Response content: {response.content}")
                
                # Enhanced fallback: try to find markets that match keywords
                question_lower = question.lower()
                # Extract key terms from question
                key_terms = []
                if "fed" in question_lower or "federal reserve" in question_lower:
                    key_terms.extend(["fed", "federal", "reserve", "rate", "interest", "cut", "hike"])
                if "rate" in question_lower:
                    key_terms.extend(["rate", "interest", "fed", "federal"])
                if "june" in question_lower or "july" in question_lower:
                    key_terms.extend(["june", "july", "2024", "2025"])
                
                # Also use all significant words
                keywords = [w for w in question_lower.split() if len(w) > 3]
                key_terms.extend(keywords)
                
                logger.info(f"Using keyword fallback with terms: {key_terms}")
                
                # Find markets that contain any keywords
                matching_markets = []
                for market in markets:
                    title = market.get("title", "").lower()
                    subtitle = market.get("subtitle", "").lower()
                    ticker = market.get("ticker", "").lower()
                    
                    # Check if any key term matches
                    matches = sum(1 for term in key_terms if term in title or term in subtitle or term in ticker)
                    if matches > 0:
                        matching_markets.append((market, matches))
                
                # Sort by number of matches
                matching_markets.sort(key=lambda x: x[1], reverse=True)
                
                if matching_markets:
                    best_match = matching_markets[0][0]
                    logger.info(f"Found {len(matching_markets)} keyword-matching markets, using best: {best_match.get('title', '')[:50]}")
                    
                    # Clean title
                    title = best_match.get("title", "")
                    if "," in title and title.startswith("yes "):
                        parts = [p.strip() for p in title.split(",yes ")]
                        title = parts[0].replace("yes ", "") if parts else title
                    
                    return [MarketMatch(
                        ticker=best_match.get("ticker", ""),
                        title=title,
                        relevance_score=0.6,
                        current_probability=best_match.get("last_price", 0.5),
                        volume_24h=best_match.get("volume", 0),
                        subtitle=best_match.get("subtitle", "")
                    )]
                
                # Last resort: return first market if available
                if markets:
                    logger.warning("Using first available market as last resort fallback")
                    title = markets[0].get("title", "")
                    if "," in title and title.startswith("yes "):
                        parts = [p.strip() for p in title.split(",yes ")]
                        title = parts[0].replace("yes ", "") if parts else title
                    
                    return [MarketMatch(
                        ticker=markets[0].get("ticker", ""),
                        title=title,
                        relevance_score=0.4,
                        current_probability=markets[0].get("last_price", 0.5),
                        volume_24h=markets[0].get("volume", 0),
                        subtitle=markets[0].get("subtitle", "")
                    )]
                return []
                
        except Exception as e:
            logger.error(f"Error mapping question to markets: {e}", exc_info=True)
            return []

