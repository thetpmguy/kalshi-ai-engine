# Kalshi AI Decision Confidence Engine

An AI-powered probability intelligence system that transforms prediction market data into decision-ready insights. This application aggregates data from multiple prediction market APIs (Kalshi, DFlow) and uses OpenAI's language models to provide clear, evidence-based probability assessments with comprehensive explanations.

## 🎯 What This Application Does

Instead of just showing raw market prices, this system provides **AI-augmented probability intelligence** that helps users understand:

- **What the probability means** - Plain English explanations of market probabilities
- **Why the market is priced this way** - Evidence-based reasoning using external data
- **What factors are driving the odds** - Key drivers with specific citations
- **What would change the probability** - Events and data that would move the market
- **Alternative scenarios** - Other possible outcomes and their likelihoods

### Example Use Cases

**Election Markets:**
- "Which party will win the House race for AZ-04?"
- Gets real-time probability from Kalshi trading
- Gathers polls, news, expert analysis, historical trends
- Explains why traders are betting at that probability level

**Economic Markets:**
- "Will the Fed cut rates before June?"
- Analyzes market depth and liquidity
- Gathers economic news, expert forecasts, related data
- Provides comprehensive explanation with evidence

**Sports Markets:**
- "Will the New York Rangers win today?"
- Searches for injuries, line movement, schedule, performance stats
- Combines market probability with real-world context
- Explains betting trends and key factors

## 💡 How This Helps Kalshi

### 1. **Increases Market Understanding**
- **Problem:** Most people don't intuitively grasp what a 63% probability means or why prices move
- **Solution:** AI explains probabilities in plain English with evidence-based reasoning
- **Impact:** More educated users → more confident traders → increased liquidity

### 2. **Drives Educated Traffic**
- **Problem:** Kalshi needs users who understand prediction markets
- **Solution:** This app educates users about market probabilities and reasoning
- **Impact:** Users learn about prediction markets → become Kalshi users → increased engagement

### 3. **Creates Non-Trader Use Cases**
- **Problem:** Kalshi is often seen as just a betting platform
- **Solution:** Positions Kalshi as decision infrastructure, not just trading
- **Impact:** Attracts researchers, strategists, planners → broader user base

### 4. **Builds Trust in Prediction Markets**
- **Problem:** People don't trust market prices without understanding
- **Solution:** Transparent, evidence-based explanations of why markets are priced
- **Impact:** Increased trust → more participation → healthier markets

### 5. **Enables Partner Program Integration**
- **Revenue Share:** Can track referrals via Kalshi partner links
- **Embedded Widgets:** Can be embedded in newsletters, media, dashboards
- **API Access:** Companies can integrate for strategy, finance, operations

### 6. **Turns Kalshi into Decision Infrastructure**
- **Vision:** Not just a trading platform, but an operating system for uncertainty
- **Value:** Kalshi becomes the "truth oracle" for probabilistic decision-making
- **Differentiation:** Unique positioning in the market

## 🏗️ Architecture & Technology Stack

### Core Technologies

#### **Backend Framework**
- **FastAPI** - Modern, fast web framework for building APIs
  - Async/await support for high performance
  - Automatic API documentation (Swagger/OpenAPI)
  - Type hints and validation with Pydantic

#### **AI/LLM Framework**
- **LangChain** - Framework for building LLM applications
  - **Used throughout the application** via modular subpackages:
    - **`langchain-openai`** - OpenAI integration
      - `ChatOpenAI` class for LLM interactions
      - Used in Market Mapper Agent and Reasoning Agent
    - **`langchain-core`** - Core functionality
      - `ChatPromptTemplate` for prompt management
      - Used for structured prompt templating in all LLM agents
    - **`langchain-community`** - Community tools and integrations
      - `DuckDuckGoSearchRun` for web search in Research Agent
  - **Key Features Used:**
    - Prompt templating and management
    - LLM abstraction layer
    - Structured output handling
    - Tool integration

- **LangGraph** - Stateful multi-agent orchestration (built on LangChain)
  - **Why LangGraph?** Enables complex, stateful workflows with:
    - Conditional routing based on state
    - Error handling and retry logic
    - Visual workflow representation
    - Easy extensibility for new agents
    - State persistence across agent calls
  - **Built on LangChain:** Uses LangChain's agent and chain concepts

- **OpenAI GPT-4 Turbo** - Language model for reasoning and market mapping
  - High-quality reasoning capabilities
  - JSON mode for structured outputs
  - Fast response times

#### **Data Sources**
- **Kalshi API** - Primary prediction market data source
  - Real-time market prices and probabilities
  - Order book data for liquidity analysis
  - Market history for trend analysis
  - Public endpoints (no authentication needed for read-only)

- **DFlow API** - Secondary prediction market source
  - Additional market coverage
  - On-chain prediction markets
  - Events and series data

- **DuckDuckGo Search** - External evidence gathering
  - News and recent developments
  - Polls and polling data
  - Expert analysis and forecasts
  - Historical trends

#### **Data Processing**
- **Pydantic** - Data validation and settings management
  - Type-safe data models
  - Automatic validation
  - Settings management with environment variables

- **httpx** - Async HTTP client
  - Fast, concurrent API calls
  - Timeout handling
  - Error recovery

#### **Frontend**
- **HTML/CSS/JavaScript** - Simple, clean web interface
  - No framework dependencies
  - Fast loading
  - Responsive design

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    User Question (Natural Language)          │
└───────────────────────┬─────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────┐
│              LangGraph Orchestration Layer                  │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  StateGraph: Maintains state across all agents       │  │
│  │  - Conditional routing                               │  │
│  │  - Error handling & retries                          │  │
│  │  - Parallel execution where possible                 │  │
│  └──────────────────────────────────────────────────────┘  │
└───────────────────────┬─────────────────────────────────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
        ▼               ▼               ▼
┌───────────────┐ ┌───────────────┐ ┌───────────────┐
│ Market Mapper │ │ Market Analyzer│ │ Research Agent│
│    Agent      │ │     Agent      │ │               │
│               │ │                │ │               │
│ Uses LLM to   │ │ Extracts real  │ │ Gathers       │
│ find relevant │ │ probability    │ │ external      │
│ markets from  │ │ from trading   │ │ evidence:     │
│ Kalshi/DFlow │ │ data           │ │ - News        │
│               │ │                │ │ - Polls       │
│ Searches with │ │ Analyzes:      │ │ - Expert      │
│ smart queries │ │ - Volume       │ │   analysis    │
│               │ │ - Spread       │ │ - Historical  │
│ Returns top   │ │ - Depth        │ │   trends      │
│ matches       │ │ - Momentum     │ │               │
└───────┬───────┘ └───────┬───────┘ └───────┬───────┘
        │                 │                 │
        └─────────┬───────┴─────────────────┘
                  │
                  ▼
        ┌───────────────────┐
        │ Reasoning Agent    │
        │                    │
        │ Synthesizes:       │
        │ - Kalshi prob      │
        │ - General knowledge│
        │ - External evidence│
        │                    │
        │ Returns:           │
        │ - Explanation      │
        │ - Key drivers      │
        │ - Alternatives     │
        │ - What would change│
        └─────────┬──────────┘
                  │
                  ▼
        ┌───────────────────┐
        │  Decision Response │
        │  - Probability     │
        │  - Confidence      │
        │  - Explanation     │
        │  - Market Evidence │
        │  - Kalshi Link     │
        └───────────────────┘
```

## 🤖 AI Agents Explained

### 1. **Market Mapper Agent** (`market_mapper.py`)

**Purpose:** Maps natural language questions to relevant Kalshi prediction markets

**Why It's Needed:**
- Users ask questions in natural language ("Will the Fed cut rates?")
- Kalshi markets have specific tickers and titles
- Need intelligent matching, not just keyword search

**How It Works:**
1. Searches Kalshi and DFlow APIs for available markets
2. Uses LLM (GPT-4) to understand question intent
3. Matches question to markets considering:
   - Exact matches (same event, timeframe)
   - Related markets (broader/narrower scopes)
   - Alternative phrasings
4. Returns top matches with relevance scores

**Technologies:**
- **LangChain** (`langchain-openai`, `langchain-core`):
  - `ChatOpenAI` for LLM interactions
  - `ChatPromptTemplate` for prompt management and templating
- OpenAI GPT-4 for semantic understanding
- Market Data Aggregator for multi-source search

**Example:**
- Question: "Which party will win the House race for AZ-04?"
- Detects "AZ-04" pattern
- Searches with query "AZ-04 house"
- Finds matching election market
- Returns market with relevance score

---

### 2. **Market Analyzer Agent** (`market_analyzer.py`)

**Purpose:** Extracts real probability from Kalshi trading data and analyzes market quality

**Why It's Needed:**
- Need actual trading probability, not estimates
- Market quality affects confidence in the probability
- Different markets have different reliability

**How It Works:**
1. Fetches detailed market data from Kalshi API
2. Extracts YES/NO probabilities from:
   - Order book (bid/ask midpoint)
   - Last trade price
   - Market data fields
3. Analyzes market metrics:
   - **Volume (24h):** Trading activity
   - **Bid-Ask Spread:** Market tightness (tighter = more liquid)
   - **Order Book Depth:** Liquidity available
   - **Open Interest:** Active positions
   - **Price Momentum:** Recent price movement
4. Calculates confidence level (high/medium/low) based on metrics

**Technologies:**
- httpx for async API calls
- Multiple endpoint fallbacks for reliability
- Probability extraction from multiple sources

**Example:**
- Market: "AZ-04 House Race"
- Extracts: 65% YES (Democrat), 35% NO (Republican)
- Volume: 10,000 contracts
- Spread: 0.02 (tight)
- Confidence: High (active, liquid market)

---

### 3. **Research Agent** (`research_agent.py`)

**Purpose:** Gathers comprehensive external evidence to explain market probabilities

**Why It's Needed:**
- Market probability alone doesn't explain "why"
- Need context: news, polls, expert opinions, trends
- Different question types need different evidence

**How It Works:**
1. Determines question type (election, sports, economics)
2. Searches multiple sources in parallel:
   - **News:** Recent developments
   - **Polls:** Polling data (for elections)
   - **Expert Analysis:** Forecasts and opinions
   - **Historical Trends:** Past patterns
   - **Injuries/Roster:** (for sports)
   - **Line Movement:** Betting trends (for sports)
   - **Schedule:** Timing information (for sports)
   - **Performance:** Statistics (for sports)
3. Combines all evidence into structured format
4. Returns comprehensive evidence package

**Technologies:**
- **LangChain** (`langchain-community`):
  - `DuckDuckGoSearchRun` tool for web search integration
- DuckDuckGo Search for web search
- Async parallel searches for speed
- Targeted query building based on question type

**Example for "AZ-04 House Race":**
- Polls: "AZ-04 congressional district polls 2024"
- News: "AZ-04 house race news 2024"
- Expert: "AZ-04 expert analysis forecast"
- Historical: "AZ-04 historical trends patterns"

---

### 4. **Reasoning Agent** (`reasoning_agent.py`)

**Purpose:** Synthesizes all information into a clear, evidence-based explanation

**Why It's Needed:**
- Raw data (probability + evidence) needs interpretation
- Users need plain English explanations
- Must combine market data with general knowledge

**How It Works:**
1. Receives:
   - Real Kalshi probability (YES/NO)
   - Market metrics (volume, spread, confidence)
   - Comprehensive external evidence
2. Uses LLM (GPT-4) to synthesize:
   - **What probability means:** Plain English explanation
   - **Why market is priced this way:** Cites specific evidence
   - **Key drivers:** Factors affecting probability
   - **Alternatives:** Other possible outcomes
   - **What would change:** Events that would move probability
3. Returns structured JSON with explanation and analysis

**Technologies:**
- **LangChain** (`langchain-openai`, `langchain-core`):
  - `ChatOpenAI` for LLM reasoning
  - `ChatPromptTemplate` for structured prompt management
- OpenAI GPT-4 for reasoning
- JSON mode for structured outputs
- Evidence citation requirements

**Example Output:**
- "The Kalshi market indicates a 65% probability that Democrats will win AZ-04..."
- "This probability is based on recent polls showing Democrat leads..."
- "Key factors: Strong Democratic incumbent, favorable district demographics..."
- "What would change: New polling data, candidate scandals, major endorsements..."

---

### 5. **Orchestrator** (`orchestrator.py`)

**Purpose:** Coordinates all agents using LangGraph stateful workflow

**Why LangGraph?**
- **Stateful:** Maintains context across all agents
- **Conditional Routing:** Handles errors and retries automatically
- **Parallel Execution:** Research can run while analyzing market
- **Visualization:** Can visualize the workflow
- **Extensibility:** Easy to add new agents or modify flow

**How It Works:**
1. **State Definition:** TypedDict with all workflow state
2. **Graph Building:** Defines nodes (agents) and edges (flow)
3. **Conditional Edges:** Routes based on state (markets found? analysis successful?)
4. **Error Handling:** Catches errors and routes to error handlers
5. **Retry Logic:** Can retry with different markets if one fails
6. **Response Building:** Combines all agent outputs into final response

**Workflow:**
```
User Question
    ↓
[Map Markets] → Finds relevant markets
    ↓ (conditional: markets found?)
[Analyze Market] → Gets real probability
    ↓ (conditional: analysis successful?)
[Gather Research] → External evidence (parallel)
    ↓
[Synthesize Reasoning] → LLM explanation
    ↓
[Build Response] → Final answer with Kalshi link
    ↓
Return to User
```

**Technologies:**
- **LangGraph** (built on LangChain) for workflow orchestration:
  - `StateGraph` for stateful workflow management
  - Conditional edges for intelligent routing
  - Error handling and retry nodes
- TypedDict for type-safe state
- LangChain integration for agent coordination

---

## 🔄 Complete Workflow Example

**User asks:** "Which party will win the House race for AZ-04?"

### Step 1: Market Mapping
- **Agent:** Market Mapper
- **Action:** Searches Kalshi for "AZ-04 house" markets
- **Result:** Finds market "AZ-04-HOUSE-2024" with ticker "AZ04HOUSE24"

### Step 2: Market Analysis
- **Agent:** Market Analyzer
- **Action:** Fetches market details, extracts probability from order book
- **Result:** 65% YES (Democrat), 35% NO (Republican)
- **Metrics:** Volume: 10K, Spread: 0.02, Confidence: High

### Step 3: Research Gathering (Parallel)
- **Agent:** Research Agent
- **Actions:** 
  - Searches: "AZ 04 congressional district polls 2024"
  - Searches: "AZ-04 house race news 2024"
  - Searches: "AZ-04 expert analysis forecast"
  - Searches: "AZ-04 historical trends"
- **Result:** Comprehensive evidence package

### Step 4: Reasoning Synthesis
- **Agent:** Reasoning Agent
- **Input:** 
  - Probability: 65% Democrat
  - Market metrics: High confidence
  - Evidence: Polls show 58% Democrat, news about strong incumbent, etc.
- **Action:** LLM synthesizes explanation
- **Output:** 
  - "The Kalshi market indicates a 65% probability that Democrats will win..."
  - "This aligns with recent polls showing 58% support..."
  - "Key factors: Strong Democratic incumbent, favorable demographics..."
  - "What would change: New polling data, major endorsements..."

### Step 5: Response Building
- **Agent:** Orchestrator
- **Action:** Combines all data into DecisionResponse
- **Result:** Complete answer with:
  - Probability: 65%
  - Confidence: High
  - Explanation: Full LLM explanation
  - Market Evidence: All external sources
  - Kalshi Link: Direct link to market

---

## 📋 Prerequisites

- **Python 3.12+** (tested with Python 3.12)
- **OpenAI API Key** (required for AI features)
- **Kalshi API** (optional - uses public endpoints, no auth needed for market data)

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/thetpmguy/kalshi-ai-engine.git
cd kalshi-ai-engine
```

### 2. Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Up Environment Variables

```bash
cp .env.example .env
```

Edit `.env` and add your OpenAI API key:

```env
# OpenAI API (Required)
OPENAI_API_KEY=your-openai-api-key-here
OPENAI_MODEL=gpt-4-turbo-preview

# Kalshi API (Optional - not needed for market data)
KALSHI_BASE_URL=https://api.cx.kalshi.com/trade-api/v2

# App Configuration
APP_NAME=Kalshi Decision Confidence Engine
DEBUG=False
```

### 5. Run the Application

```bash
python main.py
```

The server will start on `http://localhost:8000`

### 6. Access the Application

- **Web UI:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/health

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
│   │   ├── market_analyzer.py    # Analyzes market & extracts probability
│   │   ├── research_agent.py     # Gathers external evidence
│   │   ├── reasoning_agent.py    # Synthesizes explanations
│   │   ├── orchestrator.py       # LangGraph workflow coordinator
│   │   └── graph_utils.py        # Graph visualization utilities
│   │
│   ├── api/                # FastAPI Application
│   │   ├── __init__.py
│   │   └── app.py          # Main API endpoints & UI serving
│   │
│   ├── models/             # Data Models
│   │   ├── __init__.py
│   │   ├── question.py     # Question and market match models
│   │   └── prediction.py   # Response models
│   │
│   └── utils/              # Utilities
│       ├── __init__.py
│       ├── config.py       # Configuration management
│       ├── kalshi_client.py      # Kalshi API client
│       ├── dflow_client.py        # DFlow API client
│       └── market_data_aggregator.py  # Multi-source aggregator
│
├── static/                 # Frontend Files
│   ├── index.html          # Main UI
│   ├── app.js              # Frontend JavaScript
│   └── style.css           # Styling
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
  "text": "Which party will win the House race for AZ-04?"
}
```

**Response:**
```json
{
  "question": "Which party will win the House race for AZ-04?",
  "probability": 0.65,
  "confidence": "high",
  "explanation": "The Kalshi market indicates a 65% probability that Democrats will win AZ-04...",
  "key_drivers": [
    {
      "factor": "Recent polls showing 58% Democrat support",
      "impact": "positive",
      "explanation": "Polls align with market probability"
    }
  ],
  "market_evidence": "Based on live Kalshi market: AZ-04 House Race (ticker: AZ04HOUSE24)",
  "alternative_outcomes": [
    {
      "scenario": "Republican wins",
      "probability": 0.35,
      "conditions": ["Late polling shifts", "Major endorsements"]
    }
  ],
  "what_would_change": [
    "New polling data showing Republican gains",
    "Major candidate endorsements",
    "Campaign finance disclosures"
  ],
  "related_markets": ["AZ-05-HOUSE-2024"],
  "market_ticker": "AZ04HOUSE24",
  "market_title": "AZ-04 House Race 2024",
  "kalshi_market_url": "https://kalshi.com/trade/AZ04HOUSE24",
  "yes_probability": 0.65,
  "no_probability": 0.35,
  "timestamp": "2024-01-15T10:30:00"
}
```

### `GET /markets/search`

Search for available markets across all sources (Kalshi + DFlow).

**Query Parameters:**
- `query` (optional): Search term
- `limit` (optional, default: 10): Maximum results

**Example:**
```
GET /markets/search?query=AZ-04&limit=5
```

### `GET /markets/{ticker}`

Get detailed information about a specific market.

**Example:**
```
GET /markets/AZ04HOUSE24
```

### `GET /debug/markets`

Debug endpoint to test market fetching and see what's available.

**Example:**
```
GET /debug/markets?limit=10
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

### `GET /health`

Health check endpoint.

## 🧪 Testing

### Manual Testing

1. Start the server:
   ```bash
   python main.py
   ```

2. Open http://localhost:8000/docs in your browser

3. Use the interactive API documentation to test endpoints

### Example Questions to Try

**Elections:**
- "Which party will win the House race for AZ-04?"
- "Will Democrats win the Senate in 2024?"

**Economics:**
- "Will the Fed cut rates before June?"
- "Is there a recession this year?"
- "Will inflation be above 3% next quarter?"

**Sports:**
- "Will the New York Rangers win today?"
- "Will the Yankees make the playoffs?"

**Crypto:**
- "Is BTC above $100k by year-end actually plausible?"

## 🔧 Configuration

All configuration is done through environment variables in `.env`:

| Variable | Required | Description | Default |
|----------|----------|-------------|---------|
| `OPENAI_API_KEY` | Yes | Your OpenAI API key | - |
| `OPENAI_MODEL` | No | OpenAI model to use | `gpt-4-turbo-preview` |
| `KALSHI_BASE_URL` | No | Kalshi API base URL | `https://api.cx.kalshi.com/trade-api/v2` |
| `APP_NAME` | No | Application name | `Kalshi Decision Confidence Engine` |
| `DEBUG` | No | Debug mode | `False` |

## 🐛 Troubleshooting

### Problem: "ModuleNotFoundError"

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

### Problem: "No markets found"

**Solution:** 
- Check your internet connection
- Verify Kalshi API is accessible
- Check logs for specific error messages
- Try the `/debug/markets` endpoint to see what's available

### Problem: "Port 8000 already in use"

**Solution:** Change the port in `main.py`:
```python
uvicorn.run("src.api.app:app", host="0.0.0.0", port=8001)
```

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

- **fastapi** - Modern web framework for building APIs
- **uvicorn** - ASGI server for FastAPI
- **openai** - OpenAI API client
- **langchain** - Base LLM framework (foundation for all LangChain packages)
- **langchain-core** - Core LangChain functionality
  - Used for: `ChatPromptTemplate` in Market Mapper and Reasoning agents
- **langchain-community** - Community tools and integrations
  - Used for: `DuckDuckGoSearchRun` tool in Research Agent
- **langchain-openai** - OpenAI integration for LangChain
  - Used for: `ChatOpenAI` LLM wrapper in Market Mapper and Reasoning agents
- **langgraph** - Stateful multi-agent workflows (built on LangChain)
  - Used for: Orchestrator workflow management
- **httpx** - Async HTTP client for API calls
- **pydantic** - Data validation and settings
- **pydantic-settings** - Settings management
- **python-dotenv** - Environment variable loading
- **typing-extensions** - Extended typing support

### Optional Dependencies

- **kalshi-python** - Kalshi API client (not needed for public endpoints)
- **duckduckgo-search** - Web search for research agent
- **ddgs** - DuckDuckGo search library
- **pytest** - Testing framework

## 🎯 Key Features

### 1. **Real-Time Probability Extraction**
- Gets actual trading probabilities from Kalshi markets
- Extracts from order book, last price, or market data
- Multiple fallback methods for reliability

### 2. **Multi-Source Market Aggregation**
- Searches both Kalshi and DFlow APIs
- Automatic fallback if one source fails
- Unified interface for all markets

### 3. **Intelligent Market Matching**
- LLM-powered semantic matching
- Handles natural language questions
- Finds relevant markets even with different phrasings

### 4. **Comprehensive Evidence Gathering**
- News and recent developments
- Polls and polling data (for elections)
- Expert analysis and forecasts
- Historical trends and patterns
- Sports-specific: injuries, line movement, schedule, performance

### 5. **Evidence-Based Reasoning**
- LLM synthesizes all information
- Cites specific evidence from external sources
- Combines market data with general knowledge
- Explains why market is priced this way

### 6. **Direct Kalshi Integration**
- "View/Trade on Kalshi" links
- Real-time market data
- Direct connection to Kalshi platform

## 🤝 Contributing

This is a personal project, but suggestions and improvements are welcome!

## 📄 License

This project is for educational and personal use.

## 🙏 Acknowledgments

- **Kalshi** - For providing public market data APIs
- **OpenAI** - For powerful language models
- **LangChain** - For LLM framework and prompt management
  - Used via `langchain-openai`, `langchain-core`, and `langchain-community`
- **LangGraph** - For stateful multi-agent orchestration (built on LangChain)
- **DFlow** - For additional prediction market data

## 📞 Support

If you encounter issues:

1. Check the [Troubleshooting](#-troubleshooting) section
2. Review the logs for error messages
3. Verify your `.env` file is configured correctly
4. Ensure all dependencies are installed
5. Try the `/debug/markets` endpoint to diagnose issues

## 🎯 Future Enhancements

- [ ] Add caching for market data
- [ ] Implement rate limiting
- [ ] Add more sophisticated market analysis
- [ ] Integrate economic calendar APIs
- [ ] Add historical price analysis
- [ ] Create enhanced web frontend
- [ ] Add user authentication
- [ ] Implement WebSocket for real-time updates
- [ ] Add unit and integration tests
- [ ] Docker containerization
- [ ] CI/CD pipeline
- [ ] Mobile app
- [ ] Browser extension

## 📚 Additional Resources

- [Kalshi API Documentation](https://docs.kalshi.com/)
- [OpenAI API Documentation](https://platform.openai.com/docs)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [LangChain Documentation](https://python.langchain.com/)
- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)

---

**Built with ❤️ for making prediction markets more accessible and understandable.**

**Repository:** https://github.com/thetpmguy/kalshi-ai-engine
