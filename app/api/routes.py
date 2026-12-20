import time

from fastapi import APIRouter, HTTPException

from langchain_core.messages import HumanMessage, AIMessage

from app.config import LLM_MODEL, EMBEDDING_MODEL
from app.agent.graph import graph, config
from app.api.schemas import ChatCompletionRequest


router = APIRouter()


# ============================================================
# ENDPOINT RAIZ
# ============================================================

@router.get("/")
def root():

    return {
        "status": "online",
        "service": "RAG G1",
        "model": LLM_MODEL,
        "embedding_model": EMBEDDING_MODEL
    }


# ============================================================
# LISTAR MODELOS
# ============================================================

@router.get("/v1/models")
def list_models():

    return {
        "object": "list",
        "data": [
            {
                "id": "rag-g1",
                "object": "model",
                "created": int(time.time()),
                "owned_by": "rag-g1"
            }
        ]
    }


# ============================================================
# IDENTIFICAR REQUISIÇÕES INTERNAS DO OPEN WEBUI
# ============================================================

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

    return any(
        marker in question
        for marker in internal_markers
    )


# ============================================================
# FORMATO OPENAI-COMPATIBLE
# ============================================================

def completion(answer, completion_id="rag-g1-completion"):

    return {
        "id": completion_id,
        "object": "chat.completion",
        "created": int(time.time()),
        "model": "rag-g1",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": answer
                },
                "finish_reason": "stop"
            }
        ]
    }


# ============================================================
# ENDPOINT CHAT COMPLETIONS
# ============================================================

@router.post("/v1/chat/completions")
def chat_completions(request: ChatCompletionRequest):

    try:

        # IDENTIFICAR A ÚLTIMA PERGUNTA

        latest_user_index = next(
            (
                i for i in range(len(request.messages) - 1, -1, -1)
                if request.messages[i].role == "user"
            ),
            None
        )

        if latest_user_index is None:

            raise HTTPException(
                status_code=400,
                detail="Nenhuma pergunta do usuário foi encontrada."
            )

        question = request.messages[
            latest_user_index
        ].content.strip()

        if not question:

            raise HTTPException(
                status_code=400,
                detail="Nenhuma pergunta do usuário foi encontrada."
            )

        # IGNORAR REQUISIÇÕES INTERNAS

        if is_openwebui_internal_request(question):

            return completion(" ", "rag-g1-internal")

        # PREPARAR HISTÓRICO

        history = []

        for message in request.messages[:latest_user_index]:

            if message.role == "user":

                history.append(
                    HumanMessage(content=message.content)
                )

            elif message.role == "assistant":

                history.append(
                    AIMessage(content=message.content)
                )

        print("\n========================================")
        print("PERGUNTA DO USUÁRIO")
        print("========================================")
        print(question)
        print("========================================")

        # EXECUTAR AGENTE

        result = graph.invoke(
            {
                "question": question,
                "messages": history,
                "relevant_chunks": [],
                "answer": ""
            },
            config
        )

        return completion(result["answer"])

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
            detail="Não foi possível concluir a resposta."
        ) from e