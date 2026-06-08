from abc import ABC, abstractmethod

class DataProvider(ABC):
    """
    Abstract base class for all Market Data Providers.
    Ensures the Trading Engine doesn't care if data is live or historical.
    """
    
    @abstractmethod
    def get_current_price(self, ticker: str) -> float:
        """Returns the current price for a given ticker."""
        pass
        
    @abstractmethod
    def get_historical_data(self, ticker: str, days: int) -> dict:
        """Returns historical data for the AI to analyze trends."""
        pass
