import logging
import asyncio
from typing import List, Dict

from src.utils.config import settings

logger = logging.getLogger(__name__)

class ResearchAgent:
    """Gathers comprehensive market evidence including news, injuries, line movement, schedule, performance"""
    
    def __init__(self):
        # Lazy import to handle missing dependency gracefully
        try:
            from langchain_community.tools import DuckDuckGoSearchRun
            self.search = DuckDuckGoSearchRun()
            self.search_available = True
        except ImportError:
            logger.warning("DuckDuckGo search not available. Install with: pip install duckduckgo-search")
            self.search = None
            self.search_available = False
    
    async def gather_context(self, question: str, market_topic: str, market_type: str = "general") -> dict:
        """
        Gather comprehensive market evidence from external sources including:
        - News and recent developments
        - Polls and polling data (for elections)
        - Expert analysis and forecasts
        - Historical data and trends
        - Related events and context
        - Injuries and roster changes (for sports)
        - Line movement and betting trends (for sports)
        - Schedule and timing information (for sports)
        - Prior performance and statistics (for sports)
        
        Args:
            question: User's original question
            market_topic: The market title/topic
            market_type: Type of market (e.g., "sports", "politics", "economics")
            
        Returns:
            Dictionary with comprehensive market evidence from external sources
        """
        if not self.search_available:
            logger.warning("Search functionality not available")
            return self._empty_context()
        
        try:
            # Determine market type
            question_lower = question.lower()
            is_sports = any(word in question_lower for word in ["win", "lose", "game", "match", "team", "player", "rangers", "yankees", "knicks"])
            is_election = any(word in question_lower for word in ["party", "election", "house", "senate", "congress", "district", "race", "candidate", "democrat", "republican", "az-", "ca-", "tx-"])
            
            # Gather multiple types of information in parallel
            tasks = [
                self._search_news(question, market_topic),
                self._search_polls_data(question, market_topic) if is_election else asyncio.create_task(asyncio.sleep(0)),
                self._search_expert_analysis(question, market_topic),
                self._search_historical_trends(question, market_topic),
                self._search_injuries_roster(question, market_topic) if is_sports else asyncio.create_task(asyncio.sleep(0)),
                self._search_line_movement(question, market_topic) if is_sports else asyncio.create_task(asyncio.sleep(0)),
                self._search_schedule(question, market_topic) if is_sports else asyncio.create_task(asyncio.sleep(0)),
                self._search_performance_stats(question, market_topic) if is_sports else asyncio.create_task(asyncio.sleep(0)),
                self._search_related_markets(question, market_topic),
                self._search_market_analysis(question, market_topic),
                self._search_recent_events(question, market_topic)
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Extract results (handle exceptions)
            news = results[0] if not isinstance(results[0], Exception) else ""
            polls_data = results[1] if not isinstance(results[1], Exception) and is_election else ""
            expert_analysis = results[2] if not isinstance(results[2], Exception) else ""
            historical_trends = results[3] if not isinstance(results[3], Exception) else ""
            injuries = results[4] if not isinstance(results[4], Exception) and is_sports else ""
            line_movement = results[5] if not isinstance(results[5], Exception) and is_sports else ""
            schedule = results[6] if not isinstance(results[6], Exception) and is_sports else ""
            performance = results[7] if not isinstance(results[7], Exception) and is_sports else ""
            related_markets = results[8] if not isinstance(results[8], Exception) else ""
            market_analysis = results[9] if not isinstance(results[9], Exception) else ""
            recent_events = results[10] if not isinstance(results[10], Exception) else []
            
            # Combine all information
            combined_evidence = []
            if news:
                combined_evidence.append(f"📰 Recent News:\n{news}")
            if polls_data:
                combined_evidence.append(f"📊 Polls & Polling Data:\n{polls_data}")
            if expert_analysis:
                combined_evidence.append(f"💡 Expert Analysis:\n{expert_analysis}")
            if historical_trends:
                combined_evidence.append(f"📈 Historical Trends:\n{historical_trends}")
            if injuries:
                combined_evidence.append(f"🏥 Injuries & Roster:\n{injuries}")
            if line_movement:
                combined_evidence.append(f"📉 Line Movement:\n{line_movement}")
            if schedule:
                combined_evidence.append(f"📅 Schedule:\n{schedule}")
            if performance:
                combined_evidence.append(f"📊 Performance & Stats:\n{performance}")
            if related_markets:
                combined_evidence.append(f"🔗 Related Markets:\n{related_markets}")
            if market_analysis:
                combined_evidence.append(f"💼 Market Analysis:\n{market_analysis}")
            if recent_events:
                events_text = "\n".join(f"- {event}" for event in recent_events)
                combined_evidence.append(f"⚡ Recent Events:\n{events_text}")
            
            combined_text = "\n\n".join(combined_evidence)
            
            return {
                "news": news[:800],
                "polls_data": polls_data[:600] if polls_data else "",
                "expert_analysis": expert_analysis[:600] if expert_analysis else "",
                "historical_trends": historical_trends[:500] if historical_trends else "",
                "injuries": injuries[:500] if injuries else "",
                "line_movement": line_movement[:400] if line_movement else "",
                "schedule": schedule[:400] if schedule else "",
                "performance": performance[:600] if performance else "",
                "related_markets": related_markets[:400] if related_markets else "",
                "recent_events": recent_events,
                "market_analysis": market_analysis[:1000],
                "combined_evidence": combined_text[:3000]  # Increased limit for comprehensive evidence
            }
            
        except Exception as e:
            logger.error(f"Error gathering research context: {e}", exc_info=True)
            return self._empty_context()
    
    def _empty_context(self) -> dict:
        """Return empty context structure"""
        return {
            "news": "",
            "polls_data": "",
            "expert_analysis": "",
            "historical_trends": "",
            "injuries": "",
            "line_movement": "",
            "schedule": "",
            "performance": "",
            "related_markets": "",
            "recent_events": [],
            "market_analysis": "",
            "combined_evidence": ""
        }
    
    async def _search_news(self, question: str, market_topic: str) -> str:
        """Search for recent news - use specific, targeted queries"""
        try:
            # Build more specific query
            query_parts = []
            if market_topic:
                query_parts.append(market_topic)
            # Extract key terms from question
            question_words = [w for w in question.split() if len(w) > 3][:3]
            query_parts.extend(question_words)
            query_parts.append("news 2024 2025")
            
            query = " ".join(query_parts)
            logger.info(f"Searching news: {query}")
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(None, self.search.run, query)
            return results[:1000] if results else ""
        except Exception as e:
            logger.warning(f"News search failed: {e}")
            return ""
    
    async def _search_injuries_roster(self, question: str, market_topic: str) -> str:
        """Search for injuries and roster changes (sports)"""
        try:
            query = f"{market_topic} injuries roster changes lineup today"
            logger.info(f"Searching injuries/roster: {query}")
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(None, self.search.run, query)
            return results[:500] if results else ""
        except Exception as e:
            logger.warning(f"Injuries search failed: {e}")
            return ""
    
    async def _search_line_movement(self, question: str, market_topic: str) -> str:
        """Search for line movement and betting trends"""
        try:
            query = f"{market_topic} betting line movement odds changes"
            logger.info(f"Searching line movement: {query}")
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(None, self.search.run, query)
            return results[:400] if results else ""
        except Exception as e:
            logger.warning(f"Line movement search failed: {e}")
            return ""
    
    async def _search_schedule(self, question: str, market_topic: str) -> str:
        """Search for schedule and timing information"""
        try:
            query = f"{market_topic} schedule game time today"
            logger.info(f"Searching schedule: {query}")
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(None, self.search.run, query)
            return results[:400] if results else ""
        except Exception as e:
            logger.warning(f"Schedule search failed: {e}")
            return ""
    
    async def _search_performance_stats(self, question: str, market_topic: str) -> str:
        """Search for prior performance and statistics"""
        try:
            query = f"{market_topic} recent performance stats record head to head"
            logger.info(f"Searching performance: {query}")
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(None, self.search.run, query)
            return results[:600] if results else ""
        except Exception as e:
            logger.warning(f"Performance search failed: {e}")
            return ""
    
    async def _search_related_markets(self, question: str, market_topic: str) -> str:
        """Search for related markets and context"""
        try:
            query = f"{market_topic} related markets similar predictions"
            logger.info(f"Searching related markets: {query}")
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(None, self.search.run, query)
            return results[:400] if results else ""
        except Exception as e:
            logger.warning(f"Related markets search failed: {e}")
            return ""
    
    async def _search_market_analysis(self, question: str, market_topic: str) -> str:
        """Search for market analysis and forecasts"""
        try:
            query = f"{market_topic} {question} analysis forecast prediction"
            logger.info(f"Searching market analysis: {query}")
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(None, self.search.run, query)
            return results[:600] if results else ""
        except Exception as e:
            logger.warning(f"Market analysis search failed: {e}")
            return ""
    
    async def _search_recent_events(self, question: str, market_topic: str) -> List[str]:
        """Search for recent events that might affect the market"""
        try:
            query = f"{market_topic} {question} recent events developments today"
            logger.info(f"Searching recent events: {query}")
            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(None, self.search.run, query)
            
            if results:
                events = [line.strip() for line in results.split('\n')[:10] if line.strip()]
                return events[:5]
            return []
        except Exception as e:
            logger.warning(f"Recent events search failed: {e}")
            return []
