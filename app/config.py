import os
from pathlib import Path
from dotenv import load_dotenv

# Caminhos do projeto
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

AGENT_DIR = BASE_DIR / "agent_description"
AGENT_FILES = ("SOUL.md", "AGENTS.md")

SKILLS_DIR = AGENT_DIR / "skills"

SKILL_FILES = {
    "VERIFICATION": "VERIFICATION.md",
}
NEWS_JSON_PATH = BASE_DIR / "data" / "news_articles.json"

# Modelos
LLM_MODEL = "openrouter/free"
EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSIONS = 1536

# Credenciais
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
DB_URI = os.getenv("DB_URI")

if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY não foi encontrada no arquivo .env")

if not OPENROUTER_API_KEY:
    raise ValueError("OPENROUTER_API_KEY não foi encontrada no arquivo .env")

if not DB_URI:
    raise ValueError("DB_URI não foi encontrada no arquivo .env")

# RAG
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
TOP_K = 10