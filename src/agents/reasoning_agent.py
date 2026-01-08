from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import json
import logging

from src.models.prediction import Driver, AlternativeOutcome
from src.utils.config import settings

logger = logging.getLogger(__name__)

class ReasoningAgent:
    """Synthesizes why the market is priced this way using all available data"""
    
    def __init__(self):
        self.llm = ChatOpenAI(
            model=settings.openai_model,
            temperature=0.3,  # Lower temperature for more consistent reasoning
            api_key=settings.openai_api_key
        )
    
    async def synthesize_reasoning(
        self, 
        question: str, 
        market_analysis: dict, 
        research_context: dict
    ) -> dict:
        """
        Synthesize why the market is priced this way using ALL available data
        
        Args:
            question: User's original question
            market_analysis: MarketAnalysis as dictionary with REAL probability
            research_context: Comprehensive research context from ResearchAgent
            
        Returns:
            Dictionary with explanation, drivers, alternatives, what_would_change
        """
        prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert at explaining prediction market probabilities using real trading data and market evidence.

Your task is to explain why the market is priced at a specific probability based on:
1. REAL market trading data (the probability comes from actual trades)
2. Market liquidity and confidence metrics
3. Recent news and events from the internet
4. Expert opinions and analysis
5. Related market data

IMPORTANT: The probability you see is REAL - it comes from actual trading on Kalshi prediction markets. 
This is not a guess - it's what traders are actually betting.

Explain:
1. Why traders are pricing the market at this specific probability
2. Key drivers and factors affecting the probability (use the research data)
3. Alternative scenarios and their likelihood
4. What events or data would change this probability

Be evidence-based, cite specific information from the research context, and explain the market's reasoning.
Return your response as valid JSON with this structure:
{
  "explanation": "Detailed explanation citing market data and research",
  "drivers": [
    {
      "factor": "Specific factor from research/news",
      "impact": "positive|negative|neutral",
      "explanation": "How this factor affects the probability, citing evidence"
    }
  ],
  "alternatives": [
    {
      "scenario": "Alternative outcome",
      "probability": 0.0-1.0,
      "conditions": ["specific condition1", "specific condition2"]
    }
  ],
  "what_would_change": [
    "Specific event or data point that would change probability",
    "Another specific event..."
  ]
}"""),
            ("human", """Question: {question}

REAL Market Trading Data (from Kalshi - Live):
- YES Probability: {yes_probability} ({yes_probability_percent}%)
- NO Probability: {no_probability} ({no_probability_percent}%)
  These are ACTUAL trading prices from Kalshi - what traders are betting RIGHT NOW
- Market Confidence: {confidence}
- Trading Volume (24h): {volume}
- Bid-Ask Spread: {spread} (tighter = more liquid)
- Order Book Depth: {depth}
- Price Momentum: {momentum}

Comprehensive Market Evidence (from external web sources):
{research_context}

Your task:
1. **Start with the Kalshi probability**: Explain what the REAL Kalshi trading probability means in plain English (e.g., "The Kalshi market indicates a 65% probability that Democrats will win AZ-04, meaning traders are currently betting that there's a 65% chance of this outcome.")
2. **Provide comprehensive analysis** combining:
   - **Kalshi market data**: What the trading probability tells us (this is REAL data from actual trades)
   - **Your general knowledge**: Context about the topic, historical patterns, general understanding
   - **External evidence**: Cite SPECIFIC information from the research context (polls, news, expert analysis, etc.)
3. **Explain why the market is priced this way**: Use the external evidence to explain why traders might be betting at this probability level
4. **Identify key drivers**: List the most important factors affecting the probability, citing specific evidence
5. **What would change**: Explain what specific events, data, or information would move the probability up or down

CRITICAL REQUIREMENTS:
- The probability you see is REAL from Kalshi trading - always state this clearly
- Use SPECIFIC evidence from the research context (cite polls, news, expert opinions)
- Combine market data with external evidence to provide a complete picture
- Be accurate and evidence-based - don't make up information
- If external evidence contradicts the market, explain why that might be

Provide your analysis as JSON.""")
        ])
        
        try:
            yes_probability = market_analysis.get("probability", 0.5)
            no_probability = 1.0 - yes_probability
            yes_probability_percent = round(yes_probability * 100, 1)
            no_probability_percent = round(no_probability * 100, 1)
            
            chain = prompt | self.llm
            response = await chain.ainvoke({
                "question": question,
                "yes_probability": yes_probability,
                "yes_probability_percent": yes_probability_percent,
                "no_probability": no_probability,
                "no_probability_percent": no_probability_percent,
                "confidence": market_analysis.get("confidence_band", "medium"),
                "volume": market_analysis.get("volume_24h", 0),
                "spread": round(market_analysis.get("bid_ask_spread", 0), 4),
                "depth": market_analysis.get("order_book_depth", {}),
                "momentum": market_analysis.get("price_momentum", "stable"),
                "research_context": self._format_research_context(research_context)
            })
            
            # Parse JSON response
            content = response.content.strip()
            
            # Remove markdown code blocks if present
            if content.startswith("```"):
                parts = content.split("```")
                if len(parts) > 1:
                    content = parts[1]
                    if content.startswith("json"):
                        content = content[4:]
                content = content.strip()
            
            parsed = json.loads(content)
            
            # Enhance explanation with probability context
            explanation = parsed.get("explanation", "Analysis in progress.")
            if "probability" not in explanation.lower() and "market" not in explanation.lower():
                explanation = f"The Kalshi market is currently trading at {yes_probability_percent}% YES probability ({no_probability_percent}% NO). {explanation}"
            
            return {
                "explanation": explanation,
                "drivers": parsed.get("drivers", []),
                "alternatives": parsed.get("alternatives", []),
                "what_would_change": parsed.get("what_would_change", [])
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse reasoning response as JSON: {e}")
            logger.debug(f"Response content: {response.content}")
            # Fallback: return explanation as text with probability
            yes_probability = market_analysis.get("probability", 0.5)
            yes_probability_percent = round(yes_probability * 100, 1)
            no_probability_percent = round((1.0 - yes_probability) * 100, 1)
            return {
                "explanation": f"The Kalshi market is trading at {yes_probability_percent}% YES ({no_probability_percent}% NO) probability. {response.content}",
                "drivers": [],
                "alternatives": [],
                "what_would_change": []
            }
        except Exception as e:
            logger.error(f"Error synthesizing reasoning: {e}", exc_info=True)
            yes_probability = market_analysis.get("probability", 0.5)
            yes_probability_percent = round(yes_probability * 100, 1)
            no_probability_percent = round((1.0 - yes_probability) * 100, 1)
            return {
                "explanation": f"Unable to generate detailed explanation. Market probability: {yes_probability_percent}% YES, {no_probability_percent}% NO.",
                "drivers": [],
                "alternatives": [],
                "what_would_change": []
            }
    
    def _format_research_context(self, research_context: dict) -> str:
        """Format research context for LLM with all available evidence from external sources"""
        # Use combined evidence if available (most comprehensive)
        if research_context.get("combined_evidence"):
            return research_context['combined_evidence']
        
        # Otherwise build from parts
        parts = []
        
        if research_context.get("news"):
            parts.append(f"📰 Recent News:\n{research_context['news']}")
        
        if research_context.get("polls_data"):
            parts.append(f"📊 Polls & Polling Data:\n{research_context['polls_data']}")
        
        if research_context.get("expert_analysis"):
            parts.append(f"💡 Expert Analysis:\n{research_context['expert_analysis']}")
        
        if research_context.get("historical_trends"):
            parts.append(f"📈 Historical Trends:\n{research_context['historical_trends']}")
        
        if research_context.get("injuries"):
            parts.append(f"🏥 Injuries & Roster Changes:\n{research_context['injuries']}")
        
        if research_context.get("line_movement"):
            parts.append(f"📉 Line Movement & Betting Trends:\n{research_context['line_movement']}")
        
        if research_context.get("schedule"):
            parts.append(f"📅 Schedule & Timing:\n{research_context['schedule']}")
        
        if research_context.get("performance"):
            parts.append(f"📊 Performance & Statistics:\n{research_context['performance']}")
        
        if research_context.get("related_markets"):
            parts.append(f"🔗 Related Markets:\n{research_context['related_markets']}")
        
        if research_context.get("market_analysis"):
            parts.append(f"💼 Market Analysis:\n{research_context['market_analysis']}")
        
        if research_context.get("recent_events"):
            events = "\n".join(f"- {event}" for event in research_context['recent_events'])
            parts.append(f"⚡ Recent Events:\n{events}")
        
        return "\n\n".join(parts) if parts else "No additional market evidence available from external sources."
