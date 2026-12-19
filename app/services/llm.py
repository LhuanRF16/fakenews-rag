from langchain_openrouter import ChatOpenRouter

from app.config import LLM_MODEL, OPENROUTER_API_KEY


llm_client = ChatOpenRouter(
    model=LLM_MODEL,
    api_key=OPENROUTER_API_KEY
)