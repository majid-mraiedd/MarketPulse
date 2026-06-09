import json
import os
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime

def get_db_connection():
    db_url = os.getenv("DATABASE_URL")
    if db_url:
        try:
            conn = psycopg2.connect(db_url)
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS sessions (
                        account_id VARCHAR(255) PRIMARY KEY,
                        starting_capital FLOAT,
                        balance FLOAT,
                        positions JSONB,
                        trade_history JSONB
                    );
                """)
                cur.execute("ALTER TABLE sessions ADD COLUMN IF NOT EXISTS balance_history JSONB DEFAULT '[]'::jsonb;")
                cur.execute("ALTER TABLE sessions ADD COLUMN IF NOT EXISTS metadata JSONB DEFAULT '{}'::jsonb;")
            conn.commit()
            return conn
        except Exception as e:
            print(f"DB Connection Error: {e}")
    return None

class Account:
    """
    Represents a single trading session/strategy.
    Manages the virtual bank balance, stock positions, and trade history.
    """
    def __init__(self, account_id, balance=10000.0, starting_capital=None, metadata=None):
        self.account_id = account_id
        self.balance = balance
        self.starting_capital = starting_capital if starting_capital is not None else balance
        self.positions = {} # e.g. {"AAPL": 10}
        self.trade_history = []
        self.balance_history = []
        self.metadata = metadata or {}
        
    def record_history(self, total_value):
        self.balance_history.append({
            "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M"),
            "value": total_value
        })

    def save_session(self, sessions_dir="sessions"):
        conn = get_db_connection()
        if conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO sessions (account_id, starting_capital, balance, positions, trade_history, balance_history, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (account_id) DO UPDATE SET
                        starting_capital = EXCLUDED.starting_capital,
                        balance = EXCLUDED.balance,
                        positions = EXCLUDED.positions,
                        trade_history = EXCLUDED.trade_history,
                        balance_history = EXCLUDED.balance_history,
                        metadata = EXCLUDED.metadata;
                """, (
                    self.account_id, 
                    self.starting_capital, 
                    self.balance, 
                    json.dumps(self.positions), 
                    json.dumps(self.trade_history),
                    json.dumps(self.balance_history),
                    json.dumps(self.metadata)
                ))
            conn.commit()
            conn.close()
            return
            
        os.makedirs(sessions_dir, exist_ok=True)
        filepath = os.path.join(sessions_dir, f"{self.account_id}.json")
        data = {
            "account_id": self.account_id,
            "starting_capital": self.starting_capital,
            "balance": self.balance,
            "positions": self.positions,
            "trade_history": self.trade_history,
            "balance_history": self.balance_history,
            "metadata": self.metadata
        }
        with open(filepath, "w") as f:
            json.dump(data, f, indent=4)
            
    @classmethod
    def get_all_account_ids(cls, sessions_dir="sessions"):
        conn = get_db_connection()
        if conn:
            with conn.cursor() as cur:
                cur.execute("SELECT account_id FROM sessions")
                rows = cur.fetchall()
            conn.close()
            return [row[0] for row in rows]
            
        os.makedirs(sessions_dir, exist_ok=True)
        return [f.replace(".json", "") for f in os.listdir(sessions_dir) if f.endswith(".json")]

    @classmethod
    def delete_session(cls, account_id, sessions_dir="sessions"):
        conn = get_db_connection()
        if conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM sessions WHERE account_id = %s", (account_id,))
            conn.commit()
            conn.close()
        else:
            filepath = os.path.join(sessions_dir, f"{account_id}.json")
            if os.path.exists(filepath):
                os.remove(filepath)

    @classmethod
    def load_session(cls, account_id, sessions_dir="sessions"):
        conn = get_db_connection()
        if conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT * FROM sessions WHERE account_id = %s", (account_id,))
                row = cur.fetchone()
            conn.close()
            if row:
                acc = cls(row["account_id"], row["balance"], row["starting_capital"])
                acc.positions = row.get("positions", {})
                acc.trade_history = row.get("trade_history", [])
                acc.balance_history = row.get("balance_history", [])
                acc.metadata = row.get("metadata", {})
                return acc
                
        filepath = os.path.join(sessions_dir, f"{account_id}.json")
        if not os.path.exists(filepath):
            return None
            
        with open(filepath, "r") as f:
            data = json.load(f)
            
        acc = cls(data["account_id"], data["balance"], data.get("starting_capital"))
        acc.positions = data.get("positions", {})
        acc.trade_history = data.get("trade_history", [])
        acc.balance_history = data.get("balance_history", [])
        acc.metadata = data.get("metadata", {})
        return acc

    def execute_trade(self, action, ticker, quantity, price, rationale=""):
        cost = quantity * price
        timestamp = datetime.now().isoformat()
        
        if action.upper() == "BUY":
            if self.balance >= cost:
                self.balance -= cost
                self.positions[ticker] = self.positions.get(ticker, 0) + quantity
                self._log_trade("BUY", ticker, quantity, price, rationale, timestamp)
                return True
        elif action.upper() == "SELL":
            if self.positions.get(ticker, 0) >= quantity:
                self.balance += cost
                self.positions[ticker] -= quantity
                if self.positions[ticker] == 0:
                    del self.positions[ticker]
                self._log_trade("SELL", ticker, quantity, price, rationale, timestamp)
                return True
        elif action.upper() == "HOLD":
            self._log_trade("HOLD", ticker, quantity, price, rationale, timestamp)
            return True
        return False

    def log_system_event(self, message):
        self.trade_history.append({
            "action": "SYSTEM",
            "ticker": "-",
            "quantity": 0,
            "price": 0.0,
            "rationale": message,
            "timestamp": datetime.utcnow().isoformat()
        })

    def _log_trade(self, action, ticker, quantity, price, rationale, timestamp):
        self.trade_history.append({
            "action": action,
            "ticker": ticker,
            "quantity": quantity,
            "price": price,
            "rationale": rationale,
            "timestamp": timestamp
        })
