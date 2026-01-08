# Kalshi AI Decision Confidence Engine

An AI-powered probability intelligence system that transforms prediction market data into decision-ready insights. This application aggregates data from multiple prediction market APIs (Kalshi, DFlow) and uses OpenAI's language models to provide clear, evidence-based probability assessments with explanations.

## 🎯 What This Does

Instead of just showing you market prices, this system:

- **Maps natural language questions** to relevant Kalshi prediction markets
- **Analyzes market depth and liquidity** to determine confidence levels
- **Gathers relevant news and context** about the topic
- **Synthesizes explanations** of why markets are priced the way they are
- **Identifies key drivers** and alternative scenarios
- **Explains what would change** the probability

**Example:** Ask "Will the Fed cut rates before June?" and get:
- A probability (e.g., 63%)
- A confidence level (high/medium/low)
- A clear explanation of why the market believes this
- Key factors driving the odds
- Alternative scenarios and their likelihood
- What events would change this probability

## 🏗️ Architecture

The application uses **LangGraph** for orchestrating multiple AI agents in a stateful workflow:

```
User Question
    ↓
[LangGraph Workflow]
    ├─→ Market Mapper Agent (LLM) → Finds relevant Kalshi markets
    │   ↓ (conditional: markets found?)
    ├─→ Market Analyzer Agent → Analyzes depth, liquidity, confidence
    │   ↓ (conditional: analysis successful?)
    ├─→ Research Agent → Gathers news and context (parallel ready)
    │   ↓
    ├─→ Reasoning Agent (LLM) → Synthesizes explanation
    │   ↓
    └─→ Build Response → Probability + Explanation + Drivers
```

### LangGraph Benefits

- **Stateful Workflow**: Maintains state across all agents
- **Conditional Routing**: Automatically handles errors and retries
- **Observability**: Visualize the workflow graph
- **Extensibility**: Easy to add new agents or modify flow
- **Error Recovery**: Built-in retry logic for failed steps

## 📋 Prerequisites

- **Python 3.12+** (tested with Python 3.12)
- **OpenAI API Key** (required for AI features)
- **Kalshi API** (optional - uses public endpoints, no auth needed for market data)

## 🚀 Quick Start

### 1. Clone or Navigate to Project

```bash
cd /Users/rk/kalshi-ai-engine
```

### 2. Activate Virtual Environment

```bash
source venv/bin/activate
```

You should see `(venv)` in your terminal prompt.

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

This will install all required packages. It may take 2-5 minutes.

### 4. Set Up Environment Variables

Create a `.env` file in the project root:

```bash
cp .env.example .env
```

Then edit `.env` and add your OpenAI API key:

```env
# OpenAI API (Required)
OPENAI_API_KEY=your_actual_openai_key_here
OPENAI_MODEL=gpt-4-turbo-preview

# Kalshi API (Optional - not needed for market data)
KALSHI_BASE_URL=https://api.elections.kalshi.com/trade-api/v2

# App Configuration
APP_NAME=Kalshi Decision Confidence Engine
DEBUG=False
```

**Important:** Never commit your `.env` file. It's already in `.gitignore`.

### 5. Verify Installation

Test that everything is installed:

```bash
python -c "import kalshi; import openai; import langchain; import fastapi; print('✅ All packages installed!')"
```

### 6. Run the Application

```bash
python main.py
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete.
```

### 7. Test the API

Open your browser to:
- **API Documentation:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/health

Or test with curl:

```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{"text": "Will the Fed cut rates before June?"}'
```

## 📁 Project Structure

```
kalshi-ai-engine/
├── .env                    # Your API keys (not in git)
├── .env.example            # Template for environment variables
├── .gitignore              # Git ignore rules
├── main.py                 # Application entry point
├── requirements.txt        # Python dependencies
├── README.md               # This file
│
├── src/
│   ├── __init__.py
│   │
│   ├── agents/             # AI Agents
│   │   ├── __init__.py
│   │   ├── market_mapper.py      # Maps questions to markets
│   │   ├── market_analyzer.py    # Analyzes market depth/liquidity
│   │   ├── research_agent.py     # Gathers news and context
│   │   ├── reasoning_agent.py    # Synthesizes explanations
│   │   └── orchestrator.py       # Coordinates all agents
│   │
│   ├── api/                # FastAPI Application
│   │   ├── __init__.py
│   │   └── app.py          # Main API endpoints
│   │
│   ├── models/             # Data Models
│   │   ├── __init__.py
│   │   ├── question.py     # Question and market models
│   │   └── prediction.py   # Response models
│   │
│   └── utils/              # Utilities
│       ├── __init__.py
│       ├── config.py       # Configuration management
│       └── kalshi_client.py # Kalshi API client
│
└── tests/                  # Tests (to be implemented)
    └── __init__.py
```

## 🔌 API Endpoints

### `POST /ask`

Ask a natural language question and get a probability assessment.

**Request:**
```json
{
  "text": "Will the Fed cut rates before June?"
}
```

**Response:**
```json
{
  "question": "Will the Fed cut rates before June?",
  "probability": 0.63,
  "confidence": "high",
  "explanation": "The market currently prices a 63% probability...",
  "key_drivers": [
    {
      "factor": "Recent inflation data",
      "impact": "positive",
      "explanation": "Lower inflation increases likelihood of rate cuts"
    }
  ],
  "market_evidence": "Based on market: FEDRATE-JUN24 (ticker: FEDRATE-JUN24)",
  "alternative_outcomes": [
    {
      "scenario": "No rate cut",
      "probability": 0.37,
      "conditions": ["Inflation remains high", "Strong job market"]
    }
  ],
  "what_would_change": [
    "Higher than expected inflation data",
    "Fed chair statements indicating hawkish stance"
  ],
  "related_markets": ["FEDRATE-SEP24"],
  "timestamp": "2024-01-15T10:30:00"
}
```

### `GET /markets/search`

Search for available Kalshi markets.

**Query Parameters:**
- `query` (optional): Search term
- `limit` (optional, default: 10): Maximum results

**Example:**
```
GET /markets/search?query=fed&limit=5
```

### `GET /markets/{ticker}`

Get detailed information about a specific market.

**Example:**
```
GET /markets/FEDRATE-JUN24
```

### `GET /health`

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "service": "Kalshi Decision Confidence Engine"
}
```

### `GET /graph/visualize`

Get the LangGraph workflow visualization (Mermaid diagram format).

**Response:**
```json
{
  "mermaid": "graph TD\n    A[map_markets] --> B{markets found?}\n    ...",
  "note": "Use this Mermaid diagram at https://mermaid.live to visualize the workflow"
}
```

You can paste the Mermaid diagram at https://mermaid.live to see a visual representation of the agent workflow.

## 🧪 Testing

### Manual Testing

1. Start the server:
   ```bash
   python main.py
   ```

2. Open http://localhost:8000/docs in your browser

3. Use the interactive API documentation to test endpoints

### Example Questions to Try

- "Will the Fed cut rates before June?"
- "Is there a recession this year?"
- "Will inflation be above 3% next quarter?"
- "Is BTC above $100k by year-end actually plausible?"

## 🔧 Configuration

All configuration is done through environment variables in `.env`:

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `OPENAI_API_KEY` | Yes | Your OpenAI API key | - |
| `OPENAI_MODEL` | No | OpenAI model to use | `gpt-4-turbo-preview` |
| `KALSHI_BASE_URL` | No | Kalshi API base URL | `https://api.elections.kalshi.com/trade-api/v2` |
| `APP_NAME` | No | Application name | `Kalshi Decision Confidence Engine` |
| `DEBUG` | No | Debug mode | `False` |

## 🐛 Troubleshooting

### Problem: "ModuleNotFoundError: No module named 'kalshi'"

**Solution:** Make sure you've activated the virtual environment and installed dependencies:
```bash
source venv/bin/activate
pip install -r requirements.txt
```

### Problem: "OpenAI API key not found"

**Solution:** Make sure you've created `.env` file with your OpenAI API key:
```bash
cp .env.example .env
# Then edit .env and add your key
```

### Problem: "Port 8000 already in use"

**Solution:** Change the port in `main.py`:
```python
uvicorn.run("src.api.app:app", host="0.0.0.0", port=8001)
```

### Problem: "No markets found"

**Solution:** 
- Check your internet connection
- Verify Kalshi API is accessible: `curl https://api.elections.kalshi.com/trade-api/v2/markets?limit=1`
- Check logs for specific error messages

### Problem: "LLM response parsing failed"

**Solution:** This is usually a temporary issue. The system will fall back to a basic response. Check logs for details.

## 📊 How It Works

### Step 1: Market Mapping
The `MarketMapperAgent` uses an LLM to understand your question and find relevant Kalshi markets. It considers:
- Exact matches (same event, same timeframe)
- Related markets (broader/narrower scopes)
- Alternative phrasings

### Step 2: Market Analysis
The `MarketAnalyzerAgent` examines:
- **Volume:** Trading activity (higher = more confidence)
- **Bid-Ask Spread:** Market tightness (tighter = more confidence)
- **Order Book Depth:** Liquidity (deeper = more confidence)

These metrics determine the confidence level (high/medium/low).

### Step 3: Research Gathering
The `ResearchAgent` searches for:
- Recent news about the topic
- Related events and data
- Context that might affect the probability

### Step 4: Reasoning Synthesis
The `ReasoningAgent` uses an LLM to:
- Explain why the market is priced this way
- Identify key drivers
- Suggest alternative scenarios
- List what would change the probability

### Step 5: Response Assembly
All information is combined into a structured `DecisionResponse` with probability, confidence, explanation, and analysis.

## 🚀 Deployment

### Local Development

```bash
python main.py
```

### Production (using Gunicorn)

```bash
pip install gunicorn
gunicorn src.api.app:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

### Docker (Future)

A Dockerfile can be added for containerized deployment.

## 🔒 Security Notes

- **Never commit `.env` file** - It contains your API keys
- **Use environment variables** in production, not `.env` files
- **Limit CORS origins** in production (currently allows all)
- **Rate limit** API endpoints in production
- **Monitor API usage** to avoid unexpected costs

## 📝 Dependencies

### Core Dependencies

- **fastapi** - Web framework
- **uvicorn** - ASGI server
- **openai** - OpenAI API client
- **langchain** - LLM framework
- **langchain-openai** - OpenAI integration for LangChain
- **langgraph** - Stateful multi-agent workflows
- **httpx** - Async HTTP client
- **pydantic** - Data validation
- **pydantic-settings** - Settings management
- **python-dotenv** - Environment variable loading
- **typing-extensions** - Extended typing support

### Optional Dependencies

- **kalshi-python** - Kalshi API client (not needed for public endpoints)
- **duckduckgo-search** - Web search for research agent
- **pytest** - Testing framework

## 🤝 Contributing

This is a personal project, but suggestions and improvements are welcome!

## 📄 License

This project is for educational and personal use.

## 🙏 Acknowledgments

- **Kalshi** - For providing public market data APIs
- **OpenAI** - For powerful language models
- **LangChain** - For LLM orchestration framework

## 📞 Support

If you encounter issues:

1. Check the [Troubleshooting](#-troubleshooting) section
2. Review the logs for error messages
3. Verify your `.env` file is configured correctly
4. Ensure all dependencies are installed

## 🎯 Future Enhancements

- [ ] Add caching for market data
- [ ] Implement rate limiting
- [ ] Add more sophisticated market analysis
- [ ] Integrate economic calendar APIs
- [ ] Add historical price analysis
- [ ] Create a web frontend
- [ ] Add user authentication
- [ ] Implement WebSocket for real-time updates
- [ ] Add unit and integration tests
- [ ] Docker containerization
- [ ] CI/CD pipeline

## 📚 Additional Resources

- [Kalshi API Documentation](https://docs.kalshi.com/)
- [OpenAI API Documentation](https://platform.openai.com/docs)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [LangChain Documentation](https://python.langchain.com/)

---

**Built with ❤️ for making prediction markets more accessible and understandable.**

