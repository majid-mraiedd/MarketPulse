import os
import itertools
from dotenv import load_dotenv

load_dotenv()

class KeyManager:
    """
    A simple Load Balancer that cycles between multiple Gemini API keys 
    to double our rate limits.
    """
    def __init__(self):
        keys = []
        if os.getenv("GEMINI_API_KEY_1"):
            keys.append(os.getenv("GEMINI_API_KEY_1"))
        if os.getenv("GEMINI_API_KEY_2"):
            keys.append(os.getenv("GEMINI_API_KEY_2"))
        if os.getenv("GEMINI_API_KEY_3"):
            keys.append(os.getenv("GEMINI_API_KEY_3"))
        
        self.keys = keys
        if not self.keys:
            print("Warning: No Gemini API keys found in .env file.")
            self.cycle = itertools.cycle([""])
        else:
            self.cycle = itertools.cycle(self.keys)

    def get_next_key(self):
        return next(self.cycle)

# Singleton instance
key_manager = KeyManager()
