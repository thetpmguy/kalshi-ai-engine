from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import logging

from src.models.question import Question
from src.models.prediction import DecisionResponse
from src.agents.orchestrator import DecisionEngine

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Kalshi Decision Confidence Engine",
    description="AI-powered probability intelligence from prediction markets",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize decision engine
engine = DecisionEngine()

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def root():
    """Root endpoint - redirects to UI"""
    from fastapi.responses import FileResponse
    import os
    index_path = os.path.join("static", "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {
        "service": "Kalshi Decision Confidence Engine",
        "status": "running",
        "docs": "/docs",
        "ui": "/static/index.html"
    }

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Kalshi Decision Confidence Engine"
    }

@app.post("/ask", response_model=DecisionResponse)
async def ask_question(question: Question):
    """
    Main endpoint: Ask a natural language question
    
    Example:
    {
        "text": "Will the Fed cut rates before June?"
    }
    """
    try:
        logger.info(f"Received question: {question.text}")
        response = await engine.process_question(question.text)
        return response
    except Exception as e:
        logger.error(f"Error processing question: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/markets/search")
async def search_markets(query: str = "", limit: int = 10):
    """
    Search for available markets across all sources (Kalshi + DFlow)
    
    Args:
        query: Search term (optional)
        limit: Maximum number of results
    """
    try:
        from src.utils.market_data_aggregator import MarketDataAggregator
        aggregator = MarketDataAggregator()
        markets = await aggregator.search_markets(query=query, limit=limit)
        
        # Group by source for response
        sources = list(set(m.get("source", "unknown") for m in markets))
        
        return {
            "markets": markets,
            "count": len(markets),
            "sources": sources,
            "sources_count": len(sources)
        }
    except Exception as e:
        logger.error(f"Error searching markets: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/markets/{ticker}")
async def get_market(ticker: str):
    """
    Get detailed market information from all available sources
    
    Args:
        ticker: Market ticker symbol
    """
    try:
        from src.utils.market_data_aggregator import MarketDataAggregator
        aggregator = MarketDataAggregator()
        details = await aggregator.get_market_details(ticker)
        if not details:
            raise HTTPException(status_code=404, detail=f"Market {ticker} not found in any source")
        return details
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting market {ticker}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/graph/visualize")
async def visualize_graph_endpoint():
    """
    Get the LangGraph workflow visualization (Mermaid diagram)
    """
    try:
        from src.agents.graph_utils import visualize_graph
        # Access the compiled graph from the engine
        compiled_graph = engine.app
        mermaid_diagram = visualize_graph(compiled_graph)
        return {
            "mermaid": mermaid_diagram,
            "note": "Use this Mermaid diagram at https://mermaid.live to visualize the workflow"
        }
    except Exception as e:
        logger.error(f"Error generating graph visualization: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/debug/markets")
async def debug_markets(limit: int = 10):
    """
    Debug endpoint to test market fetching
    Returns raw market data to help diagnose issues
    """
    try:
        from src.utils.market_data_aggregator import MarketDataAggregator
        aggregator = MarketDataAggregator()
        
        # Test Kalshi directly
        from src.utils.kalshi_client import KalshiService
        kalshi = KalshiService()
        kalshi_markets = await kalshi.search_markets(limit=limit, status=None)
        
        # Test aggregator
        all_markets = await aggregator.search_markets(limit=limit, status=None)
        
        # Test available sources
        available_sources = await aggregator.get_available_sources()
        
        return {
            "kalshi_direct": {
                "count": len(kalshi_markets),
                "markets": kalshi_markets[:5] if kalshi_markets else []
            },
            "aggregator": {
                "count": len(all_markets),
                "markets": all_markets[:5] if all_markets else [],
                "sources": list(set(m.get("source", "unknown") for m in all_markets))
            },
            "available_sources": available_sources,
            "note": "This endpoint helps debug market fetching issues"
        }
    except Exception as e:
        logger.error(f"Error in debug endpoint: {e}", exc_info=True)
        return {
            "error": str(e),
            "traceback": str(e.__traceback__) if hasattr(e, '__traceback__') else None
        }

