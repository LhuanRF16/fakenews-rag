from fastapi import FastAPI

from app.api.routes import router

from app.config import (
    LLM_MODEL,
    EMBEDDING_MODEL,
    NEWS_JSON_PATH
)

from app.services.documents import (
    load_documents_from_json,
    index_documents
)


app = FastAPI(
    title="RAG G1 API",
    description="RAG com LangGraph, PostgreSQL, PGVector e OpenRouter",
    version="1.0.0"
)

app.include_router(router)


if __name__ == "__main__":

    import uvicorn

    print("\n========================================")
    print("RAG G1 API")
    print("========================================")

    print(f"LLM: {LLM_MODEL}")
    print(f"Embedding: {EMBEDDING_MODEL}")
    print("API: http://localhost:8000")

    print("\nEndpoints:")
    print("GET  http://localhost:8000/")
    print("GET  http://localhost:8000/v1/models")
    print("POST http://localhost:8000/v1/chat/completions")
    print("========================================")

    if NEWS_JSON_PATH.exists():

        documents = load_documents_from_json(NEWS_JSON_PATH)

        index_documents(documents)

    else:

        print(f"Arquivo {NEWS_JSON_PATH} não encontrado.")

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000
    )