import os

from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/townsquare")
JWT_SECRET = os.getenv("JWT_SECRET", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
PORT = int(os.getenv("PORT", "5000"))
TESTING = os.getenv("TESTING") == "1"
