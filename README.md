# MarketPulse (Virtual Edition)

## 1. Project Overview
MarketPulse is an AI-driven, modular financial simulation engine. It provides a "Sandbox Environment" for users to test investment strategies using virtual capital against both Live Market Data and Historical Time-Travel Data. The core differentiator is the Agentic Research Layer, which acts as a personal financial co-pilot to explain the "why" behind market volatility.

## 2. Business Logic & Vision
**Mission:** To lower the barrier to entry for financial literacy by gamifying the learning process while utilizing sophisticated, real-world data pipelines.
**Core Value:** A safe, risk-free environment that prioritizes decision rationale over profit-seeking.
**The User Experience:** The platform treats trading sessions as "files," allowing users to save their progress, pause a simulation, or step back in time to "re-play" historical market crashes.

## 3. Technical Architecture
The system is built on an Interface-Driven Design, ensuring that the trading engine remains decoupled from the data source.

**A. Data Layer (The "Provider" Interface)**
*   **Live Provider:** Fetches real-time price updates via market APIs (Alpha Vantage/Yahoo Finance).
*   **Historical Provider:** Streams data from local CSV/Parquet files to enable backtesting.
*   **Normalization:** Both providers output consistent data formats to the engine, allowing the app to swap between "Live" and "Backtest" modes seamlessly.

**B. Trading Engine (The "Logic")**
*   **State Management:** An object-oriented Account class maintains current balance, stock positions, and trade history.
*   **Persistence:** All state changes are serialized to `.json` files within the `/sessions` directory. This creates a persistent "file-explorer" experience for the user.

**C. Agentic Reasoning Layer (The "Brain")**
*   **Synthesis Engine:** Uses LLM-based agents to analyze price movements.
*   **Prompt Chain:** 
    1.  *Fundamental Agent* analyzes financial metrics.
    2.  *Technical Agent* monitors chart patterns.
    3.  *Portfolio Manager* provides a "Conviction Score" and recommends Buy/Sell actions based on the user's defined risk profile.

## 4. Project Development Phases
*   **Phase 1: Core Engine** - Build the Account and Simulator classes for CLI-based trade execution.
*   **Phase 2: Provider Pattern** - Implement abstract data handlers to bridge the gap between CSVs and Live APIs.
*   **Phase 3: Persistence** - Develop the JSON-based session file system for saving/loading states.
*   **Phase 4: AI Agent Integration** - Develop the prompt-chain for research, conviction scoring, and rationale logging.
*   **Phase 5: Dashboard UI** - Deploy the front-end using Streamlit for an interactive, professional dashboard.

## 5. Security, Engineering Standards & Execution

*   **Execution Modes (Auto-Pilot):**
    *   **Human-in-the-Loop (Manual Mode):** Automated execution is paused. The AI provides intelligence and a "Rationale Log", but the user must provide authorization for every trade. Best for active learning.
    *   **Auto-Pilot Mode:** The AI is authorized to execute trades autonomously based on its Conviction Score without user prompting. This is designed for long-term (e.g., one month) hands-free simulations.
*   **Deployment & Scheduling (Render Strategy):** To support a month-long hands-free simulation on free-tier cloud platforms like Render, the system will run on a scheduled interval, waking up every 6 hours (4 times a day). This "quarterly" daily approach perfectly aligns with Pre-Market, Mid-Day, Market Close, and After-Hours analysis while ensuring API quotas are never exceeded.
*   **Multi-Bucket Market Screener:** To find hidden gems without overloading the API, the system will scan up to 30 stocks per cycle across three buckets: (1) Stable Blue Chips, (2) Small-Cap / Unusual Volume Penny Stocks, and (3) The current account portfolio.
*   **Data Integrity:** All AI-based suggestions include a "Rationale Log"—a snapshot of the data used at the time of the recommendation—for auditing and learning purposes.
*   **Modularity:** The codebase is designed so that new data sources (e.g., Cryptocurrency or Forex APIs) can be plugged in by creating a new Provider class without modifying the engine logic.
