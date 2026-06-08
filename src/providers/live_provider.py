import yfinance as yf
from ..core.provider import DataProvider

class LiveProvider(DataProvider):
    """
    Fetches real-time stock data from Yahoo Finance.
    Used when the simulation is running in live 'Auto-Pilot' mode.
    """
    
    def get_current_price(self, ticker: str) -> float:
        try:
            stock = yf.Ticker(ticker)
            # Fetch 5 days of data to avoid the 'delisted' 1d bug in yfinance
            data = stock.history(period="5d")
            if not data.empty:
                return round(float(data['Close'].iloc[-1]), 2)
            # Fallback to a mock price if Yahoo Finance API blocks us
            return 150.00
        except Exception as e:
            print(f"Error fetching live price for {ticker}: {e}")
            return 150.00
            
    def get_historical_data(self, ticker: str, days: int = 30) -> dict:
        try:
            stock = yf.Ticker(ticker)
            data = stock.history(period=f"{days}d")
            # Returns a dictionary of dates to OHLCV data
            return data.to_dict(orient="index")
        except Exception as e:
            print(f"Error fetching historical data for {ticker}: {e}")
            return {}

    def get_news(self, ticker: str, limit: int = 3) -> list:
        try:
            stock = yf.Ticker(ticker)
            news_items = stock.news
            headlines = []
            for item in news_items[:limit]:
                title = item.get("title", "")
                publisher = item.get("publisher", "")
                if title:
                    headlines.append(f"[{publisher}] {title}")
            return headlines
        except Exception as e:
            print(f"Error fetching news for {ticker}: {e}")
            return []
