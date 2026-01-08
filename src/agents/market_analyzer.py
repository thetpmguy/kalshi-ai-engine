from typing import Optional
import logging

from src.models.question import MarketAnalysis
from src.utils.market_data_aggregator import MarketDataAggregator

logger = logging.getLogger(__name__)

class MarketAnalyzerAgent:
    """Analyzes market depth, liquidity, and extracts real probability from trading"""
    
    def __init__(self):
        self.market_aggregator = MarketDataAggregator()
    
    async def analyze_market(self, ticker: str) -> Optional[MarketAnalysis]:
        """
        Perform deep analysis of a single market and extract real probability
        
        Args:
            ticker: Market ticker symbol
            
        Returns:
            MarketAnalysis object with real probability from market trading
        """
        try:
            # Get market details from aggregator (tries all sources)
            # First, determine source from ticker or try all
            details = await self.market_aggregator.get_market_details(ticker)
            if not details:
                logger.error(f"No details returned for market {ticker} from any source")
                return None
            
            source = details.get("source", "unknown")
            logger.info(f"Analyzing market {ticker} from source: {source}")
            
            market = details.get("market", {})
            orderbook = details.get("orderbook", {})
            
            # Get REAL probability from market data - prioritize yes_probability
            # This is the actual trading price, which represents market's probability estimate
            probability = details.get("yes_probability") or details.get("probability")
            
            if probability is None or probability == 0:
                # Try to extract from market data directly
                probability = (
                    market.get("last_price") or
                    market.get("yes_bid") or
                    market.get("yes_ask") or
                    market.get("yes_price") or
                    market.get("current_price") or
                    market.get("price")
                )
            
            # If still no probability, calculate from order book
            if probability is None or probability == 0:
                bids = orderbook.get("bids", [])
                asks = orderbook.get("asks", [])
                if bids and asks:
                    best_bid = float(bids[0].get("price", 0)) if bids else 0
                    best_ask = float(asks[0].get("price", 1)) if asks else 1
                    probability = (best_bid + best_ask) / 2
                    logger.info(f"Calculated probability from order book: {probability:.2%}")
            
            # Ensure probability is between 0 and 1
            if probability is None or probability == 0:
                logger.warning(f"Could not extract probability from market {ticker}, using fallback")
                probability = 0.5
            else:
                probability = max(0.0, min(1.0, float(probability)))
                logger.info(f"✅ Market {ticker} probability: {probability:.2%} (from actual Kalshi trading data)")
            
            # Extract market metrics
            volume_24h = market.get("volume", market.get("volume_24h", 0))
            open_interest = market.get("open_interest", 0)
            
            # Analyze order book for liquidity
            bids = orderbook.get("bids", [])
            asks = orderbook.get("asks", [])
            
            # Calculate bid-ask spread (tighter = more liquid = more confident)
            if bids and asks:
                best_bid = float(bids[0].get("price", 0)) if bids else 0
                best_ask = float(asks[0].get("price", 1)) if asks else 1
                bid_ask_spread = best_ask - best_bid
            else:
                # If no order book, estimate spread based on volume
                bid_ask_spread = 0.05 if volume_24h > 1000 else 0.1
            
            # Calculate order book depth (top 5 levels)
            depth_bids = sum(float(b.get("size", 0)) for b in bids[:5])
            depth_asks = sum(float(a.get("size", 0)) for a in asks[:5])
            total_depth = depth_bids + depth_asks
            
            # Determine price momentum from market data
            price_momentum = "stable"
            if market.get("price_change_24h"):
                change = float(market.get("price_change_24h", 0))
                if change > 0.05:
                    price_momentum = "rising"
                elif change < -0.05:
                    price_momentum = "falling"
            
            # Calculate volatility estimate
            volatility = bid_ask_spread  # Proxy for volatility
            
            # Determine confidence level based on real market metrics
            confidence = self._calculate_confidence(
                volume_24h, 
                bid_ask_spread, 
                total_depth,
                open_interest
            )
            
            logger.info(f"Market analysis complete: prob={probability:.2%}, confidence={confidence}, volume={volume_24h}")
            
            return MarketAnalysis(
                ticker=ticker,
                current_price=probability,  # This is the real probability
                probability=probability,    # Real probability from market trading
                volume_24h=volume_24h,
                bid_ask_spread=bid_ask_spread,
                order_book_depth={"bids": depth_bids, "asks": depth_asks},
                price_momentum=price_momentum,
                volatility=volatility,
                confidence_band=confidence
            )
            
        except Exception as e:
            logger.error(f"Error analyzing market {ticker}: {e}", exc_info=True)
            return None
    
    def _calculate_confidence(
        self, 
        volume: float, 
        spread: float, 
        depth: float,
        open_interest: float = 0
    ) -> str:
        """
        Determine confidence level based on real market metrics
        
        High: High volume, tight spread, deep order book, high open interest
        Medium: Moderate metrics
        Low: Low volume, wide spread, shallow order book
        """
        # High confidence criteria - active, liquid market
        if (volume > 10000 or open_interest > 5000) and spread < 0.02 and depth > 1000:
            return "high"
        
        # Medium confidence criteria - moderate activity
        elif (volume > 1000 or open_interest > 500) and spread < 0.05 and depth > 100:
            return "medium"
        
        # Low confidence (default) - thin market
        return "low"
