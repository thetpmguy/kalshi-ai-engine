import httpx
import logging
from typing import List, Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class DFlowService:
    """Client for DFlow Prediction Market Metadata API"""
    
    def __init__(self):
        self.base_url = "https://prediction-markets-api.dflow.net"
        self.client = httpx.AsyncClient(
            timeout=30.0,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": "Kalshi-AI-Engine/1.0"
            }
        )
    
    async def get_events(
        self,
        with_nested_markets: bool = True,
        status: Optional[str] = None,
        series_tickers: Optional[str] = None,
        limit: int = 200
    ) -> List[Dict]:
        """
        Fetch events with nested markets from DFlow API
        
        Args:
            with_nested_markets: Include nested markets in response
            status: Filter by market status ('active', 'initialized', etc.)
            series_tickers: Comma-separated series tickers to filter
            limit: Maximum number of events to return
            
        Returns:
            List of events with nested markets
        """
        try:
            params = {
                "withNestedMarkets": "true" if with_nested_markets else "false",
                "limit": min(limit, 200)  # API max limit
            }
            
            if status:
                params["status"] = status
            if series_tickers:
                params["seriesTickers"] = series_tickers
            
            logger.info(f"Fetching DFlow events: {params}")
            response = await self.client.get(
                f"{self.base_url}/api/v1/events",
                params=params
            )
            response.raise_for_status()
            
            data = response.json()
            events = data.get("events", [])
            
            logger.info(f"Successfully fetched {len(events)} events from DFlow")
            return events
            
        except httpx.HTTPError as e:
            logger.error(f"HTTP error fetching DFlow events: {e}")
            return []
        except Exception as e:
            logger.error(f"Error fetching DFlow events: {e}", exc_info=True)
            return []
    
    async def get_tags_by_categories(self) -> Dict[str, List[str]]:
        """Get tags organized by categories"""
        try:
            response = await self.client.get(
                f"{self.base_url}/api/v1/tags_by_categories"
            )
            response.raise_for_status()
            data = response.json()
            return data.get("tagsByCategories", {})
        except Exception as e:
            logger.error(f"Error fetching tags by categories: {e}")
            return {}
    
    async def get_series(
        self,
        category: Optional[str] = None,
        tags: Optional[str] = None
    ) -> List[Dict]:
        """Get series filtered by category and/or tags"""
        try:
            params = {}
            if category:
                params["category"] = category
            if tags:
                params["tags"] = tags
            
            response = await self.client.get(
                f"{self.base_url}/api/v1/series",
                params=params
            )
            response.raise_for_status()
            data = response.json()
            return data.get("series", [])
        except Exception as e:
            logger.error(f"Error fetching series: {e}")
            return []
    
    async def search_markets(
        self,
        query: str = "",
        limit: int = 50,
        status: Optional[str] = "active"
    ) -> List[Dict]:
        """
        Search for markets by converting DFlow events/markets to a common format
        
        Args:
            query: Search term (filters client-side)
            limit: Maximum results
            status: Market status filter
            
        Returns:
            List of markets in common format
        """
        try:
            events = await self.get_events(
                with_nested_markets=True,
                status=status,
                limit=limit * 2  # Get more to filter
            )
            
            # Flatten events and markets into a single list
            markets = []
            for event in events:
                if event.get("markets"):
                    for market in event["markets"]:
                        # Convert DFlow format to common format
                        market_data = {
                            "ticker": market.get("ticker", ""),
                            "title": market.get("title", event.get("title", "")),
                            "subtitle": event.get("subtitle", ""),
                            "event_ticker": event.get("ticker", ""),
                            "series_ticker": event.get("seriesTicker", ""),
                            "status": market.get("status", ""),
                            "volume": market.get("volume", 0),
                            "open_interest": market.get("openInterest", 0),
                            "accounts": market.get("accounts", {}),
                            # DFlow uses token addresses, not direct prices
                            # We'll need to get price from trading API or use order book
                            "last_price": None,  # Would need to fetch from trading API
                            "source": "dflow"
                        }
                        markets.append(market_data)
            
            # Client-side filtering if query provided
            if query:
                query_lower = query.lower()
                markets = [
                    m for m in markets
                    if query_lower in m.get("title", "").lower()
                    or query_lower in m.get("subtitle", "").lower()
                    or query_lower in m.get("ticker", "").lower()
                ]
            
            return markets[:limit]
            
        except Exception as e:
            logger.error(f"Error searching DFlow markets: {e}", exc_info=True)
            return []
    
    async def get_market_details(self, ticker: str) -> Optional[Dict]:
        """
        Get detailed market information
        
        Note: DFlow markets use token addresses, so we'd need to integrate
        with their trading API to get current prices/probabilities
        """
        try:
            # Search for the market
            events = await self.get_events(
                with_nested_markets=True,
                limit=500
            )
            
            for event in events:
                if event.get("markets"):
                    for market in event["markets"]:
                        if market.get("ticker") == ticker:
                            return {
                                "market": market,
                                "event": event,
                                "accounts": market.get("accounts", {}),
                                "source": "dflow"
                            }
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting DFlow market details: {e}")
            return None
    
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()

