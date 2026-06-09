import os
from .account import Account
from .agents import AgentBrain
from ..providers.live_provider import LiveProvider

class Simulator:
    """
    The orchestrator engine. Loads accounts, fetches data, prompts AI, and executes trades.
    """
    def __init__(self, sessions_dir="sessions", tickers=None):
        if tickers is None:
            tickers = [
                # Top 50
                "AAPL", "MSFT", "GOOGL", "AMZN", "META", "TSLA", "NVDA", "NFLX", "AMD", "INTC",
                "JPM", "BAC", "WFC", "GS", "MS", "V", "MA", "AXP", "C", "JNJ",
                "UNH", "PFE", "ABBV", "MRK", "TMO", "PG", "KO", "PEP", "WMT", "COST",
                "XOM", "CVX", "COP", "SLB", "EOG", "BA", "LMT", "CAT", "DE", "MMM",
                "DIS", "CMCSA", "VZ", "T", "NEE", "DUK", "SO", "PLD", "AMT", "CCI",
                # Expanded 50
                "ORCL", "CRM", "ADBE", "CSCO", "IBM", "QCOM", "TXN", "AVGO", "INTU", "NOW",
                "BLK", "SPGI", "SCHW", "MDT", "SYK", "ISRG", "GILD", "BMY", "CVS", "CI",
                "HD", "LOW", "TGT", "SBUX", "MCD", "NKE", "TJX", "EL", "CL", "KMB",
                "VLO", "MPC", "PSX", "OXY", "HON", "GE", "UPS", "UNP", "RTX", "GD",
                "CHTR", "TMUS", "AEP", "SRE", "D", "EXC", "EQIX", "PSA", "O", "SPG"
            ]
            
        self.sessions_dir = sessions_dir
        os.makedirs(self.sessions_dir, exist_ok=True)
        self.accounts = []
        self.tickers = tickers
        
        # Instantiate our modules!
        self.provider = LiveProvider()
        self.brain = AgentBrain()

    def load_all_accounts(self):
        self.accounts = []
        for filename in os.listdir(self.sessions_dir):
            if filename.endswith(".json"):
                account_id = filename.replace(".json", "")
                acc = Account.load_session(account_id, self.sessions_dir)
                if acc:
                    self.accounts.append(acc)
        return self.accounts

    def create_account(self, account_id, initial_balance=10000.0, metadata=None):
        acc = Account(account_id, initial_balance, metadata=metadata)
        acc.save_session(self.sessions_dir)
        self.accounts.append(acc)
        return acc

    def run_initial_scan(self, account):
        """
        Runs an immediate, one-off market scan for a brand new account 
        so it can decide its initial capital allocation before joining the 6-hour loop.
        """
        print(f"Running Initial Scan for {account.account_id}...")
        
        market_data = {}
        for ticker in self.tickers:
            price = self.provider.get_current_price(ticker)
            news = self.provider.get_news(ticker)
            market_data[ticker] = {
                "current_price": price,
                "recent_news": news
            }
            
        decisions = self.brain.evaluate_market([account], market_data)
        
        decision_block = decisions.get(account.account_id, {})
        for decision in decision_block.get("decisions", []):
            if decision.get("action") in ["BUY", "SELL"]:
                action = decision["action"]
                ticker = decision["ticker"]
                quantity = decision["quantity"]
                rationale = decision.get("rationale", "")
                price = market_data.get(ticker, {}).get("current_price", 0.0)
                
                if price > 0:
                    account.execute_trade(action, ticker, quantity, price, rationale)
        
        # Calculate total value and record history
        total_value = account.balance
        if "last_known_prices" not in account.metadata:
            account.metadata["last_known_prices"] = {}
            
        for tkr, qty in account.positions.items():
            price = market_data.get(tkr, {}).get("current_price", 0.0)
            total_value += qty * price
            account.metadata["last_known_prices"][tkr] = price
            
        account.record_history(total_value)
        account.metadata["scan_count"] = 0
        account.log_system_event("Initialization Scan Completed. Portfolio successfully structured.")
        
        account.save_session(self.sessions_dir)

    def liquidate_account(self, account):
        """
        Forces a sale of all currently held positions at the live market price.
        """
        positions = list(account.positions.keys())
        for ticker in positions:
            price = self.provider.get_current_price(ticker)
            if price > 0:
                quantity = account.positions[ticker]
                account.execute_trade("SELL", ticker, quantity, price, "USER OVERRIDE: End of month liquidation to calculate final profit margins.")
        account.save_session(self.sessions_dir)

    def run_cycle(self):
        """
        This is the main loop that will run every 6 hours via Render.
        """
        # CRITICAL FIX: Ensure we load all accounts from the database before running the cycle!
        self.load_all_accounts()
        
        print(f"Running Simulator Cycle for {len(self.accounts)} accounts...")
        
        if len(self.accounts) == 0:
            print("No accounts to process. Exiting cycle.")
            return

        # Step 1: Fetch Live Prices & News
        print("Fetching live market data and news headlines...")
        market_data = {}
        for ticker in self.tickers:
            price = self.provider.get_current_price(ticker)
            news = self.provider.get_news(ticker)
            market_data[ticker] = {
                "current_price": price,
                "recent_news": news
            }
            
        # Step 2: Send Batch Prompt to Gemini API
        print("Consulting Agentic Brain...")
        decisions = self.brain.evaluate_market(self.accounts, market_data)
        
        # Step 3: Execute Trades based on AI decisions
        for acc in self.accounts:
            scan_count = acc.metadata.get("scan_count", 0) + 1
            acc.metadata["scan_count"] = scan_count
            
            decision_block = decisions.get(acc.account_id, {})
            decisions_made = 0
            
            for decision in decision_block.get("decisions", []):
                if decision.get("action") in ["BUY", "SELL", "HOLD"]:
                    action = decision["action"]
                    ticker = decision.get("ticker", "-")
                    quantity = decision.get("quantity", 0)
                    rationale = decision.get("rationale", "")
                    
                    # Verify price from our fetched data
                    price = market_data.get(ticker, {}).get("current_price", 0.0) if ticker != "-" else 0.0
                    
                    if action in ["BUY", "SELL"] and price > 0:
                        success = acc.execute_trade(action, ticker, quantity, price, rationale)
                        if success:
                            decisions_made += 1
                            print(f"[{acc.account_id}] {action} {quantity} {ticker} at ${price}")
                    elif action == "HOLD":
                        acc.execute_trade("HOLD", ticker, 0, price, rationale)
                        decisions_made += 1
                        
            overall_rationale = decision_block.get("overall_rationale", "")
            if overall_rationale:
                acc.log_system_event(f"Scan {scan_count} Completed. AI Rationale: {overall_rationale}")
            else:
                acc.log_system_event(f"Scan {scan_count} Completed. {decisions_made} assets analyzed.")
            
            # Calculate total value and record history
            total_value = acc.balance
            if "last_known_prices" not in acc.metadata:
                acc.metadata["last_known_prices"] = {}
                
            for tkr, qty in acc.positions.items():
                price = market_data.get(tkr, {}).get("current_price", 0.0)
                total_value += qty * price
                acc.metadata["last_known_prices"][tkr] = price
                
            acc.record_history(total_value)
            
            # Save state back to JSON
            acc.save_session(self.sessions_dir)
        
        print("Cycle complete. Sessions saved.")
