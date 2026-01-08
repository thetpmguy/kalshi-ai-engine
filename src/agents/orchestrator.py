from datetime import datetime
from typing import List, Optional, Literal, Annotated
import logging
import asyncio

from langgraph.graph import StateGraph, END
from typing_extensions import TypedDict

from src.agents.market_mapper import MarketMapperAgent
from src.agents.market_analyzer import MarketAnalyzerAgent
from src.agents.research_agent import ResearchAgent
from src.agents.reasoning_agent import ReasoningAgent
from src.models.question import MarketMatch, MarketAnalysis
from src.models.prediction import (
    DecisionResponse, 
    ConfidenceLevel, 
    Driver, 
    AlternativeOutcome
)

logger = logging.getLogger(__name__)

# Define the state that flows through the graph
class DecisionState(TypedDict):
    """State that flows through the LangGraph workflow"""
    question: str
    market_matches: List[MarketMatch]
    primary_market: Optional[MarketMatch]
    market_analysis: Optional[MarketAnalysis]
    research_context: dict
    reasoning: dict
    response: Optional[DecisionResponse]
    error: Optional[str]
    retry_count: int
    max_retries: int

class DecisionEngine:
    """Main orchestrator using LangGraph for agent coordination"""
    
    def __init__(self):
        self.mapper = MarketMapperAgent()
        self.analyzer = MarketAnalyzerAgent()
        self.researcher = ResearchAgent()
        self.reasoner = ReasoningAgent()
        
        # Build the graph
        self.graph = self._build_graph()
        self.app = self.graph.compile()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow"""
        workflow = StateGraph(DecisionState)
        
        # Add nodes (agents)
        workflow.add_node("map_markets", self._map_markets_node)
        workflow.add_node("analyze_market", self._analyze_market_node)
        workflow.add_node("gather_research", self._gather_research_node)
        workflow.add_node("synthesize_reasoning", self._synthesize_reasoning_node)
        workflow.add_node("build_response", self._build_response_node)
        workflow.add_node("handle_error", self._handle_error_node)
        workflow.add_node("handle_no_market", self._handle_no_market_node)
        
        # Set entry point
        workflow.set_entry_point("map_markets")
        
        # Add conditional edges
        workflow.add_conditional_edges(
            "map_markets",
            self._should_continue_after_mapping,
            {
                "continue": "analyze_market",
                "no_markets": "handle_no_market",
                "error": "handle_error"
            }
        )
        
        workflow.add_conditional_edges(
            "analyze_market",
            self._should_continue_after_analysis,
            {
                "continue": "gather_research",
                "retry": "map_markets",  # Retry with different markets if analysis fails
                "error": "handle_error"
            }
        )
        
        # Research and reasoning can run in parallel (but we'll do sequential for simplicity)
        workflow.add_edge("gather_research", "synthesize_reasoning")
        workflow.add_edge("synthesize_reasoning", "build_response")
        workflow.add_edge("build_response", END)
        workflow.add_edge("handle_error", END)
        workflow.add_edge("handle_no_market", END)
        
        return workflow
    
    # Node functions
    async def _map_markets_node(self, state: DecisionState) -> DecisionState:
        """Node: Map question to relevant markets"""
        try:
            logger.info(f"[Node: map_markets] Processing question: {state['question']}")
            market_matches = await self.mapper.map_question_to_markets(state['question'])
            
            if market_matches:
                logger.info(f"[Node: map_markets] Found {len(market_matches)} markets")
                state['market_matches'] = market_matches
                state['primary_market'] = market_matches[0]
            else:
                logger.warning("[Node: map_markets] No markets found")
                state['market_matches'] = []
                state['primary_market'] = None
                
        except Exception as e:
            logger.error(f"[Node: map_markets] Error: {e}", exc_info=True)
            state['error'] = f"Error mapping markets: {str(e)}"
            
        return state
    
    async def _analyze_market_node(self, state: DecisionState) -> DecisionState:
        """Node: Analyze the primary market"""
        try:
            if not state.get('primary_market'):
                state['error'] = "No primary market to analyze"
                return state
                
            primary_market = state['primary_market']
            logger.info(f"[Node: analyze_market] Analyzing market: {primary_market.ticker}")
            
            market_analysis = await self.analyzer.analyze_market(primary_market.ticker)
            
            if market_analysis:
                logger.info(f"[Node: analyze_market] Analysis complete. Confidence: {market_analysis.confidence_band}")
                state['market_analysis'] = market_analysis
            else:
                logger.warning(f"[Node: analyze_market] Could not analyze market {primary_market.ticker}")
                state['error'] = f"Could not analyze market {primary_market.ticker}"
                
        except Exception as e:
            logger.error(f"[Node: analyze_market] Error: {e}", exc_info=True)
            state['error'] = f"Error analyzing market: {str(e)}"
            
        return state
    
    async def _gather_research_node(self, state: DecisionState) -> DecisionState:
        """Node: Gather research context"""
        try:
            if not state.get('primary_market'):
                state['research_context'] = {}
                return state
                
            primary_market = state['primary_market']
            logger.info(f"[Node: gather_research] Gathering research for: {primary_market.title}")
            
            # Determine market type for better research
            question_lower = state['question'].lower()
            market_type = "sports" if any(word in question_lower for word in ["win", "lose", "game", "match", "team", "player", "rangers", "yankees", "knicks"]) else "general"
            
            research_context = await self.researcher.gather_context(
                state['question'],
                primary_market.title,
                market_type=market_type
            )
            
            state['research_context'] = research_context
            logger.info("[Node: gather_research] Research gathered")
            
        except Exception as e:
            logger.error(f"[Node: gather_research] Error: {e}", exc_info=True)
            # Don't fail the workflow if research fails
            state['research_context'] = {}
            
        return state
    
    async def _synthesize_reasoning_node(self, state: DecisionState) -> DecisionState:
        """Node: Synthesize reasoning from all gathered information"""
        try:
            if not state.get('market_analysis'):
                state['error'] = "No market analysis available for reasoning"
                return state
                
            logger.info("[Node: synthesize_reasoning] Synthesizing reasoning...")
            
            reasoning = await self.reasoner.synthesize_reasoning(
                state['question'],
                state['market_analysis'].dict(),
                state.get('research_context', {})
            )
            
            state['reasoning'] = reasoning
            logger.info("[Node: synthesize_reasoning] Reasoning synthesized")
            
        except Exception as e:
            logger.error(f"[Node: synthesize_reasoning] Error: {e}", exc_info=True)
            state['error'] = f"Error synthesizing reasoning: {str(e)}"
            
        return state
    
    async def _build_response_node(self, state: DecisionState) -> DecisionState:
        """Node: Build final response"""
        try:
            if not state.get('market_analysis') or not state.get('primary_market'):
                state['error'] = "Missing required data to build response"
                return state
                
            logger.info("[Node: build_response] Building response...")
            
            market_analysis = state['market_analysis']
            primary_market = state['primary_market']
            reasoning = state.get('reasoning', {})
            
            # Get market details to extract YES/NO probabilities
            market_details = None
            yes_prob = market_analysis.probability
            no_prob = 1.0 - yes_prob
            
            # Try to get more detailed market info for YES/NO probabilities
            try:
                from src.utils.market_data_aggregator import MarketDataAggregator
                aggregator = MarketDataAggregator()
                market_details = await aggregator.get_market_details(primary_market.ticker)
                if market_details:
                    yes_prob = market_details.get("yes_probability", market_analysis.probability)
                    no_prob = market_details.get("no_probability", 1.0 - market_analysis.probability)
            except Exception as e:
                logger.warning(f"Could not get detailed market info: {e}")
            
            # Build Kalshi market URL
            kalshi_url = self._build_kalshi_market_url(primary_market.ticker)
            
            response = DecisionResponse(
                question=state['question'],
                probability=yes_prob,  # YES probability
                confidence=ConfidenceLevel(market_analysis.confidence_band),
                explanation=reasoning.get("explanation", "Analysis in progress."),
                key_drivers=self._parse_drivers(reasoning.get("drivers", [])),
                market_evidence=f"Based on live Kalshi market: {primary_market.title} (ticker: {primary_market.ticker})",
                alternative_outcomes=self._parse_alternatives(reasoning.get("alternatives", [])),
                what_would_change=reasoning.get("what_would_change", []),
                related_markets=[m.ticker for m in state.get('market_matches', [])[1:3]],
                timestamp=datetime.now(),
                market_ticker=primary_market.ticker,
                market_title=primary_market.title,
                kalshi_market_url=kalshi_url,
                yes_probability=yes_prob,
                no_probability=no_prob
            )
            
            state['response'] = response
            logger.info(f"[Node: build_response] Response built. Probability: {response.probability}")
            
        except Exception as e:
            logger.error(f"[Node: build_response] Error: {e}", exc_info=True)
            state['error'] = f"Error building response: {str(e)}"
            
        return state
    
    async def _handle_error_node(self, state: DecisionState) -> DecisionState:
        """Node: Handle errors"""
        error_msg = state.get('error', 'Unknown error')
        logger.error(f"[Node: handle_error] {error_msg}")
        
        response = self._create_error_response(state['question'], error_msg)
        state['response'] = response
        return state
    
    async def _handle_no_market_node(self, state: DecisionState) -> DecisionState:
        """Node: Handle case where no markets found"""
        logger.warning("[Node: handle_no_market] No markets found for question")
        
        response = self._create_no_market_response(state['question'])
        state['response'] = response
        return state
    
    # Conditional edge functions
    def _should_continue_after_mapping(self, state: DecisionState) -> Literal["continue", "no_markets", "error"]:
        """Decide next step after mapping markets"""
        if state.get('error'):
            return "error"
        if not state.get('market_matches') or len(state['market_matches']) == 0:
            return "no_markets"
        return "continue"
    
    def _should_continue_after_analysis(self, state: DecisionState) -> Literal["continue", "retry", "error"]:
        """Decide next step after analyzing market"""
        if state.get('error'):
            # Check if we should retry
            retry_count = state.get('retry_count', 0)
            max_retries = state.get('max_retries', 1)
            
            if retry_count < max_retries and state.get('market_matches') and len(state['market_matches']) > 1:
                # Try next market
                logger.info(f"[Conditional] Retrying with next market (attempt {retry_count + 1})")
                state['retry_count'] = retry_count + 1
                # Move to next market
                if len(state['market_matches']) > 1:
                    state['primary_market'] = state['market_matches'][1]
                    state['error'] = None  # Clear error for retry
                return "retry"
            return "error"
        
        if not state.get('market_analysis'):
            return "error"
            
        return "continue"
    
    # Helper methods
    def _parse_drivers(self, drivers_data: List[dict]) -> List[Driver]:
        """Parse drivers from reasoning response"""
        drivers = []
        for d in drivers_data:
            if isinstance(d, dict):
                drivers.append(Driver(
                    factor=d.get("factor", ""),
                    impact=d.get("impact", "neutral"),
                    explanation=d.get("explanation", "")
                ))
        return drivers
    
    def _parse_alternatives(self, alternatives_data: List[dict]) -> List[AlternativeOutcome]:
        """Parse alternative outcomes from reasoning response"""
        alternatives = []
        for a in alternatives_data:
            if isinstance(a, dict):
                alternatives.append(AlternativeOutcome(
                    scenario=a.get("scenario", ""),
                    probability=float(a.get("probability", 0.0)),
                    conditions=a.get("conditions", [])
                ))
        return alternatives
    
    def _create_no_market_response(self, question: str) -> DecisionResponse:
        """Handle case where no markets found"""
        return DecisionResponse(
            question=question,
            probability=0.0,  # Use 0.0 instead of 0.5 to indicate no data
            confidence=ConfidenceLevel.LOW,
            explanation="No relevant markets found for this question. This could mean: 1) The Kalshi API may not be returning markets (check /debug/markets endpoint), 2) The question doesn't match any active prediction markets, 3) The markets may have closed, or 4) The topic isn't available. Try: 'Will the Fed cut rates before June?' or check the debug endpoint to see if markets are being fetched.",
            key_drivers=[],
            market_evidence="No market data available - markets may not be accessible. Check server logs or /debug/markets endpoint.",
            alternative_outcomes=[],
            what_would_change=[],
            related_markets=[],
            timestamp=datetime.now()
        )
    
    def _build_kalshi_market_url(self, ticker: str) -> str:
        """Build direct link to Kalshi market for viewing/trading"""
        # Kalshi market URLs typically follow this pattern
        # Try multiple possible URL formats
        base_urls = [
            f"https://kalshi.com/trade/{ticker}",
            f"https://trade.kalshi.com/trade/{ticker}",
            f"https://kalshi.com/markets/{ticker}",
            f"https://trade.kalshi.com/markets/{ticker}"
        ]
        # Return the most likely URL (first one)
        return base_urls[0]
    
    def _create_error_response(self, question: str, error: str) -> DecisionResponse:
        """Handle errors"""
        return DecisionResponse(
            question=question,
            probability=0.0,  # Use 0.0 to indicate error/no data
            confidence=ConfidenceLevel.LOW,
            explanation=f"An error occurred while processing your question: {error}. Unable to retrieve market data from Kalshi. Please check your connection and try again, or the Kalshi API may be temporarily unavailable.",
            key_drivers=[],
            market_evidence=f"Error retrieving market data: {error}",
            alternative_outcomes=[],
            what_would_change=[],
            related_markets=[],
            timestamp=datetime.now()
        )
    
    async def process_question(self, question: str) -> DecisionResponse:
        """
        Process a user question through the LangGraph workflow
        
        Args:
            question: User's natural language question
            
        Returns:
            DecisionResponse with probability, explanation, and analysis
        """
        # Initialize state
        initial_state: DecisionState = {
            "question": question,
            "market_matches": [],
            "primary_market": None,
            "market_analysis": None,
            "research_context": {},
            "reasoning": {},
            "response": None,
            "error": None,
            "retry_count": 0,
            "max_retries": 1
        }
        
        try:
            logger.info(f"Starting LangGraph workflow for question: {question}")
            
            # Run the graph
            final_state = await self.app.ainvoke(initial_state)
            
            # Return the response
            if final_state.get('response'):
                return final_state['response']
            else:
                # Fallback error response
                return self._create_error_response(
                    question, 
                    final_state.get('error', 'Unknown error occurred')
                )
                
        except Exception as e:
            logger.error(f"Error in LangGraph workflow: {e}", exc_info=True)
            return self._create_error_response(question, str(e))
