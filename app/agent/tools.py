import json

from langchain_core.tools import tool
from app.agent.skills import carregar_habilidade

from app.agent.nodes import (
    contextualize_question,
    retrieve_documents
)


@tool
def pesquisar_rag(query: str) -> str:
    """
    Pesquisa notícias e verificações de fatos no banco
    de dados PostgreSQL utilizando busca semântica.

    Utilize quando precisar consultar evidências sobre
    notícias, acontecimentos ou afirmações factuais.

    A consulta deve ser clara, independente e escrita
    em português do Brasil.
    """

    print("\n========================================")
    print("[TOOL] pesquisar_rag INICIADA")
    print("========================================")
    print(f"Consulta: {query}")

    try:

        state = {
            "question": query,
            "messages": []
        }

        # Query Rewriting

        rewrite_result = contextualize_question(state)

        state.update(rewrite_result)

        # Consulta real ao banco de dados

        retrieval_result = retrieve_documents(state)

        chunks = retrieval_result["relevant_chunks"]

        documents = []

        # Exibir documentos recuperados

        logs = [
            "\n========================================",
            "CHUNKS ENVIADOS AO AGENTE",
            f"Consulta: {state['retrieval_question']}",
            "========================================"
        ]

        for i, chunk in enumerate(chunks, start=1):

            metadata = chunk.get("metadata") or {}

            document = {
                "article_id": chunk["article_id"],
                "chunk_id": chunk["chunk_id"],
                "titulo": chunk["titulo"],
                "text": chunk["text"],
                "similarity": float(chunk["similarity"]),
                "url": metadata.get("url", ""),
                "data": metadata.get("data", "")
            }

            documents.append(document)

            logs.extend([
                f"\nDocumento {i}",
                f"Título: {document['titulo']}",
                f"Similaridade: {document['similarity']:.4f}",
                f"URL: {document['url']}"
            ])

        logs.extend([
            f"\nTotal de chunks enviados: {len(documents)}",
            "========================================",
            "[TOOL] pesquisar_rag FINALIZADA"
        ])

        print("\n".join(logs), flush=True)

        return json.dumps({
            "status": "success" if documents else "no_results",
            "query": state["retrieval_question"],
            "total_documents": len(documents),
            "documents": documents
        }, ensure_ascii=False, default=str)

    except Exception as e:

        print(f"[TOOL] Erro na consulta: {e}")

        return json.dumps({
            "status": "error",
            "query": query,
            "message": "Não foi possível executar a consulta.",
            "documents": []
        }, ensure_ascii=False)


# ============================================================
# FERRAMENTAS DISPONÍVEIS AO AGENTE
# ============================================================

tools = [
    pesquisar_rag,
    carregar_habilidade
]