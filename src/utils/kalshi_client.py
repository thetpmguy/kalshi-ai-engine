import httpx
import logging
from typing import List, Dict, Optional
from src.utils.config import settings

logger = logging.getLogger(__name__)

class KalshiService:
    """Client for Kalshi public API - no authentication needed for market data"""
    
    def __init__(self):
        self.base_url = settings.kalshi_base_url
        self.client = httpx.AsyncClient(
            timeout=30.0,
            headers={
                "Accept": "application/json",
                "User-Agent": "Kalshi-AI-Engine/1.0"
            }
        )
    
    async def search_markets(
        self, 
        query: str = "", 
        limit: int = 50,
        status: Optional[str] = None
    ) -> List[Dict]:
        """
        Search for markets using Kalshi public API
        
        Args:
            query: Search term (optional - filters client-side)
            limit: Maximum number of markets to return
            status: Market status filter (e.g., 'open', 'closed')
        """
        try:
            # Try multiple API endpoints
            endpoints_to_try = [
                f"{self.base_url}/markets",
                "https://api.cx.kalshi.com/trade-api/v2/markets",
                "https://api.elections.kalshi.com/trade-api/v2/markets"
            ]
            
            markets = []
            last_error = None
            
            for endpoint in endpoints_to_try:
                try:
                    params = {"limit": min(limit, 100)}  # API might have max limit
                    if status:
                        params["status"] = status
                    
                    # Add search query if provided (Kalshi API supports search parameter)
                    if query:
                        params["search"] = query
                        params["query"] = query
                    
                    logger.info(f"Trying Kalshi API endpoint: {endpoint} with params: {params}")
                    response = await self.client.get(endpoint, params=params)
                    
                    # Log response status
                    logger.info(f"Response status: {response.status_code}")
                    
                    response.raise_for_status()
                    
                    data = response.json()
                    
                    # Log response structure for debugging
                    logger.debug(f"Response type: {type(data)}, keys: {list(data.keys()) if isinstance(data, dict) else 'N/A'}")
                    
                    # Handle different response formats
                    if isinstance(data, dict):
                        markets = data.get("markets", data.get("data", data.get("events", [])))
                        # Some APIs return nested structures
                        if not markets and "data" in data:
                            markets = data["data"].get("markets", [])
                    elif isinstance(data, list):
                        markets = data
                    else:
                        markets = []
                    
                    if markets:
                        logger.info(f"✅ Successfully fetched {len(markets)} markets from {endpoint}")
                        # Log first market for debugging
                        if markets:
                            logger.info(f"Sample market: {markets[0].get('title', 'No title')[:50]}")
                        break
                    else:
                        logger.warning(f"Endpoint {endpoint} returned empty markets list")
                        
                except httpx.HTTPStatusError as e:
                    last_error = f"HTTP {e.response.status_code}: {e.response.text[:200]}"
                    logger.warning(f"Failed to fetch from {endpoint}: {last_error}")
                    continue
                except httpx.HTTPError as e:
                    last_error = str(e)
                    logger.warning(f"HTTP error from {endpoint}: {e}")
                    continue
                except Exception as e:
                    last_error = str(e)
                    logger.warning(f"Error with {endpoint}: {e}", exc_info=True)
                    continue
            
            if not markets:
                error_msg = f"No markets found from any Kalshi API endpoint. Last error: {last_error}"
                logger.error(error_msg)
                # Try one more time with minimal params
                try:
                    logger.info("Attempting minimal request to test API connectivity...")
                    test_response = await self.client.get("https://api.cx.kalshi.com/trade-api/v2/markets", params={"limit": 5})
                    test_data = test_response.json()
                    logger.info(f"Test response structure: {type(test_data)}, status: {test_response.status_code}")
                except Exception as test_e:
                    logger.error(f"API connectivity test failed: {test_e}")
                return []
            
            # Client-side filtering if query provided
            if query:
                query_lower = query.lower()
                filtered = [
                    m for m in markets
                    if query_lower in m.get("title", "").lower()
                    or query_lower in m.get("subtitle", "").lower()
                    or query_lower in m.get("ticker", "").lower()
                    or query_lower in m.get("event_ticker", "").lower()
                ]
                markets = filtered if filtered else markets  # If no matches, return all
            
            return markets[:limit]
            
        except Exception as e:
            logger.error(f"Error searching markets: {e}", exc_info=True)
            return []
    
    async def get_market_details(self, ticker: str) -> Optional[Dict]:
        """
        Get detailed market information including order book and current price
        
        Args:
            ticker: Market ticker symbol
            
        Returns:
            Dictionary with market data, orderbook, and probability
        """
        try:
            # Try multiple endpoints - also try with different formats
            endpoints_to_try = [
                f"{self.base_url}/markets/{ticker}",
                f"https://api.cx.kalshi.com/trade-api/v2/markets/{ticker}",
                f"https://api.elections.kalshi.com/trade-api/v2/markets/{ticker}",
                # Try with event ticker format
                f"{self.base_url}/events/{ticker}",
                f"https://api.cx.kalshi.com/trade-api/v2/events/{ticker}",
                f"https://api.elections.kalshi.com/trade-api/v2/events/{ticker}"
            ]
            
            market = None
            for endpoint in endpoints_to_try:
                try:
                    logger.info(f"Fetching market details from: {endpoint}")
                    market_response = await self.client.get(endpoint)
                    market_response.raise_for_status()
                    market = market_response.json()
                    
                    # Handle different response formats
                    if isinstance(market, dict) and "market" in market:
                        market = market["market"]
                    
                    if market:
                        break
                except httpx.HTTPStatusError as e:
                    if e.response.status_code == 404:
                        logger.warning(f"Market {ticker} not found at {endpoint}")
                    continue
                except Exception as e:
                    logger.warning(f"Error fetching from {endpoint}: {e}")
                    continue
            
            if not market:
                logger.error(f"Could not fetch market {ticker} from any endpoint")
                return None
            
            # Get order book
            orderbook = {"bids": [], "asks": []}
            orderbook_endpoints = [
                f"{self.base_url}/markets/{ticker}/orderbook",
                f"https://api.cx.kalshi.com/trade-api/v2/markets/{ticker}/orderbook",
                f"https://api.elections.kalshi.com/trade-api/v2/markets/{ticker}/orderbook"
            ]
            
            for endpoint in orderbook_endpoints:
                try:
                    orderbook_response = await self.client.get(endpoint)
                    orderbook_response.raise_for_status()
                    orderbook_data = orderbook_response.json()
                    
                    # Handle different response formats
                    if isinstance(orderbook_data, dict):
                        orderbook = {
                            "bids": orderbook_data.get("bids", orderbook_data.get("yes_bids", [])),
                            "asks": orderbook_data.get("asks", orderbook_data.get("yes_asks", []))
                        }
                    if orderbook["bids"] or orderbook["asks"]:
                        break
                except:
                    continue
            
            # Extract YES/NO probabilities from market data
            # Kalshi markets have different formats, try multiple fields
            yes_probability = None
            no_probability = None
            
            if market:
                # Try different possible fields for YES price/probability
                yes_probability = (
                    market.get("last_price") or
                    market.get("yes_bid") or
                    market.get("yes_ask") or
                    market.get("yes_price") or
                    market.get("current_price") or
                    market.get("price")
                )
                
                # Calculate NO probability (1 - YES)
                if yes_probability is not None:
                    no_probability = 1.0 - float(yes_probability)
                
                # If probability is None or 0, try to calculate from order book
                if yes_probability is None or yes_probability == 0:
                    if orderbook.get("bids") and orderbook.get("asks"):
                        best_bid = float(orderbook["bids"][0].get("price", 0)) if orderbook["bids"] else 0
                        best_ask = float(orderbook["asks"][0].get("price", 1)) if orderbook["asks"] else 1
                        yes_probability = (best_bid + best_ask) / 2
                        no_probability = 1.0 - yes_probability
                
                # If still no probability, try to get from market structure
                if yes_probability is None or yes_probability == 0:
                    # Some markets have yes_bid and yes_ask separately
                    yes_bid = market.get("yes_bid")
                    yes_ask = market.get("yes_ask")
                    if yes_bid and yes_ask:
                        yes_probability = (float(yes_bid) + float(yes_ask)) / 2
                        no_probability = 1.0 - yes_probability
                
                # Last resort: default
                if yes_probability is None or yes_probability == 0:
                    yes_probability = 0.5
                    no_probability = 0.5
                    logger.warning(f"Using default probability 0.5 for market {ticker}")
                else:
                    yes_probability = float(yes_probability)
                    no_probability = float(no_probability)
                    logger.info(f"Market {ticker} - YES: {yes_probability:.2%}, NO: {no_probability:.2%}")
            
            return {
                "market": market,
                "orderbook": orderbook,
                "probability": yes_probability,  # Main probability (YES)
                "yes_probability": yes_probability,
                "no_probability": no_probability
            }
            
        except Exception as e:
            logger.error(f"Error getting market details for {ticker}: {e}", exc_info=True)
            return None
    
    async def get_events(self, limit: int = 10) -> List[Dict]:
        """Get list of events"""
        try:
            endpoints_to_try = [
                f"{self.base_url}/events",
                "https://api.cx.kalshi.com/trade-api/v2/events",
                "https://api.elections.kalshi.com/trade-api/v2/events"
            ]
            
            for endpoint in endpoints_to_try:
                try:
                    response = await self.client.get(endpoint, params={"limit": limit})
                    response.raise_for_status()
                    data = response.json()
                    events = data.get("events", data.get("data", []))
                    if events:
                        return events
                except:
                    continue
            
            return []
        except Exception as e:
            logger.error(f"Error getting events: {e}")
            return []
    
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
