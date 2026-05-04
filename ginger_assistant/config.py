import os
from dotenv import load_dotenv

load_dotenv()

NEBIUS_API_KEY = os.environ.get("NEBIUS_API_KEY", "")
NEBIUS_BASE_URL = os.environ.get("NEBIUS_BASE_URL", "https://api.studio.nebius.com/v1/")
NEBIUS_MODEL = os.environ.get("NEBIUS_MODEL", "Qwen/Qwen3-32B")

MAX_TOOL_ROUNDS = 3
