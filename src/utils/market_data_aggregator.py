"""
Aggregates market data from multiple prediction market APIs
Currently supports: Kalshi and DFlow
"""
import logging
from typing import List, Dict, Optional
from src.utils.kalshi_client import KalshiService
from src.utils.dflow_client import DFlowService

logger = logging.getLogger(__name__)

class MarketDataAggregator:
    """
    Aggregates prediction market data from multiple sources
    Provides a unified interface to search across all available markets
    """
    
    def __init__(self):
        self.kalshi = KalshiService()
        self.dflow = DFlowService()
        self.sources = ["kalshi", "dflow"]  # Can add more sources here
    
    async def search_markets(
        self,
        query: str = "",
        limit: int = 50,
        status: Optional[str] = None,
        sources: Optional[List[str]] = None
    ) -> List[Dict]:
        """
        Search markets across all available sources
        
        Args:
            query: Search term
            limit: Maximum results per source
            status: Market status filter
            sources: Which sources to use (default: all)
            
        Returns:
            Combined list of markets from all sources
        """
        if sources is None:
            sources = self.sources
        
        all_markets = []
        
        # Search Kalshi
        if "kalshi" in sources:
            try:
                logger.info("Searching Kalshi markets...")
                kalshi_markets = await self.kalshi.search_markets(
                    query=query,
                    limit=limit,
                    status=status
                )
                # Tag with source
                for market in kalshi_markets:
                    market["source"] = "kalshi"
                all_markets.extend(kalshi_markets)
                logger.info(f"Found {len(kalshi_markets)} markets from Kalshi")
                if kalshi_markets:
                    logger.info(f"Sample Kalshi market: {kalshi_markets[0].get('title', 'No title')[:50]}")
            except Exception as e:
                logger.error(f"Error searching Kalshi: {e}", exc_info=True)
        
        # Search DFlow
        if "dflow" in sources:
            try:
                logger.info("Searching DFlow markets...")
                dflow_markets = await self.dflow.search_markets(
                    query=query,
                    limit=limit,
                    status=status
                )
                all_markets.extend(dflow_markets)
                logger.info(f"Found {len(dflow_markets)} markets from DFlow")
            except Exception as e:
                logger.error(f"Error searching DFlow: {e}")
        
        # Sort by relevance/volume and return top results
        # Prioritize markets with higher volume or better matches
        sorted_markets = sorted(
            all_markets,
            key=lambda m: (
                m.get("volume", 0) or 0,
                m.get("open_interest", 0) or 0
            ),
            reverse=True
        )
        
        logger.info(f"Total markets found: {len(all_markets)} from {len(sources)} sources")
        return sorted_markets[:limit * 2]  # Return more to allow for filtering
    
    async def get_market_details(self, ticker: str, source: Optional[str] = None) -> Optional[Dict]:
        """
        Get market details, trying all sources if source not specified
        
        Args:
            ticker: Market ticker
            source: Specific source to use (optional)
            
        Returns:
            Market details or None
        """
        if source:
            sources = [source]
        else:
            sources = self.sources
        
        for src in sources:
            try:
                if src == "kalshi":
                    details = await self.kalshi.get_market_details(ticker)
                    if details:
                        details["source"] = "kalshi"
                        return details
                elif src == "dflow":
                    details = await self.dflow.get_market_details(ticker)
                    if details:
                        return details
            except Exception as e:
                logger.warning(f"Error getting market from {src}: {e}")
                continue
        
        return None
    
    async def get_available_sources(self) -> List[str]:
        """Get list of available/working data sources"""
        available = []
        
        # Test Kalshi
        try:
            markets = await self.kalshi.search_markets(limit=1)
            if markets:
                available.append("kalshi")
        except:
            pass
        
        # Test DFlow
        try:
            events = await self.dflow.get_events(limit=1)
            if events:
                available.append("dflow")
        except:
            pass
        
        return available
    
    async def close(self):
        """Close all client connections"""
        await self.kalshi.close()
        await self.dflow.close()

