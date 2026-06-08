import google.generativeai as genai
import json
from ..utils.key_manager import key_manager

class AgentBrain:
    def __init__(self):
        # We don't configure here. We configure per-request to load balance.
        pass

    def _configure_api(self):
        key = key_manager.get_next_key()
        genai.configure(api_key=key)
        # Using Gemini 3.5 Flash as it is fast, highly capable, and extremely cost-effective
        self.model = genai.GenerativeModel("gemini-3.5-flash")

    def evaluate_market(self, accounts, market_data):
        """
        Batch evaluates the market for multiple accounts in a single API call!
        This completely eliminates the risk of hitting rate limits.
        """
        self._configure_api()
        prompt = self._build_prompt(accounts, market_data)
        
        try:
            response = self.model.generate_content(prompt)
            
            # Parse the JSON response
            text = response.text.strip()
            if text.startswith("```json"):
                text = text[7:-3].strip()
            elif text.startswith("```"):
                text = text[3:-3].strip()
                
            return json.loads(text)
        except Exception as e:
            print(f"Error during AI evaluation: {e}")
            return {}

    def _build_prompt(self, accounts, market_data):
        prompt = f"MARKET DATA SUMMARY:\n{json.dumps(market_data, indent=2)}\n\n"
        
        prompt += """
You are MarketPulse, an elite Senior Investor and Portfolio Manager.
Your objective is to maximize profits within a strict **ONE MONTH timeframe**. You must be aggressive but calculated. Do not buy long-term hold stocks; focus on short-to-medium term catalysts that will print returns within 30 days.
You carefully analyze both mathematical price action AND the latest market news headlines to decide exactly how much capital to deploy right now, and how much cash to save.
If you read bearish news, scandals, or potential negative leaks, you will aggressively protect capital by selling or holding cash. If you read highly bullish catalysts, you may allocate more heavily.

Below is a list of trading accounts you manage, including their current liquid cash and open positions.
For each account, evaluate the market data and provide a trade decision (BUY, SELL, or HOLD).

Return ONLY a valid JSON dictionary where the keys are the account_ids, and the values contain an array of 'decisions'. You can execute multiple trades (buy and sell different stocks) in the exact same turn to rebalance the portfolio!
Format:
{
  "account_1": {
    "overall_rationale": "Rebalancing portfolio by taking profit on TSLA and buying AAPL.",
    "decisions": [
      {
        "action": "SELL",
        "ticker": "TSLA",
        "quantity": 5,
        "rationale": "News indicates supply chain issues. Selling to protect capital."
      },
      {
        "action": "BUY",
        "ticker": "AAPL",
        "quantity": 10,
        "rationale": "Deploying freed cash into AAPL due to strong technical breakout."
      }
    ]
  }
}
"""
        prompt += "\nACCOUNTS TO EVALUATE:\nIMPORTANT: Each account has a unique STRATEGY and SECTOR FOCUS. You MUST strictly adhere to their individual mandates:\n"
        for acc in accounts:
            strategy = acc.metadata.get("strategy", "Balanced/Logical")
            sector = acc.metadata.get("sector", "Diversified (All Markets)")
            acc_info = {
                "account_id": acc.account_id,
                "liquid_cash": acc.balance,
                "positions": acc.positions,
                "strategy_mandate": strategy,
                "sector_mandate": sector
            }
            prompt += json.dumps(acc_info, indent=2) + "\n"
            
        return prompt
