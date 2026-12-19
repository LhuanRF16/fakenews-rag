import time

from fastapi import APIRouter, HTTPException

from app.config import LLM_MODEL, EMBEDDING_MODEL
from app.agent.graph import graph, config
from app.api.schemas import ChatCompletionRequest


router = APIRouter()


@router.get("/")
def root():

    return {
        "status": "online",
        "service": "RAG G1",
        "model": LLM_MODEL,
        "embedding_model": EMBEDDING_MODEL
    }


@router.get("/v1/models")
def list_models():

    return {
        "object": "list",
        "data": [{
            "id": "rag-g1",
            "object": "model",
            "created": int(time.time()),
            "owned_by": "rag-g1"
        }]
    }


def is_openwebui_internal_request(question: str):

    internal_markers = [
        "### Task:",
        "Generate a concise title",
        "Suggest 3-5 relevant follow-up questions",
        "Generate 1-3 broad tags",
        "### Chat History:",
        "<chat_history>",
        "### Guidelines:",
        "### Output:",
        "JSON format:"
    ]

    for marker in internal_markers:

        if marker in question:
            return True

    return False


@router.post("/v1/chat/completions")
def chat_completions(request: ChatCompletionRequest):

    try:

        question = ""

        for message in reversed(request.messages):

            if message.role == "user":
                question = message.content
                break

        if not question:

            raise HTTPException(
                status_code=400,
                detail="Nenhuma pergunta do usuário foi encontrada."
            )

        if is_openwebui_internal_request(question):

            return {
                "id": "rag-g1-internal",
                "object": "chat.completion",
                "created": int(time.time()),
                "model": "rag-g1",
                "choices": [{
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": " "
                    },
                    "finish_reason": "stop"
                }]
            }

        print("\n\n========================================")
        print("PERGUNTA DO USUÁRIO")
        print("========================================")
        print(question)
        print("========================================")

        result = graph.invoke(
            {
                "question": question,
                "relevant_chunks": [],
                "answer": ""
            },
            config
        )

        answer = result["answer"]

        return {
            "id": "rag-g1-completion",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": "rag-g1",
            "choices": [{
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": answer
                },
                "finish_reason": "stop"
            }]
        }

    except HTTPException:
        raise

    except Exception as e:

        print("\n========================================")
        print("ERRO NO RAG")
        print("========================================")
        print(repr(e))
        print("========================================")

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )