import json
import re

import requests
from bs4 import BeautifulSoup
from langchain_core.messages import HumanMessage, SystemMessage

from app.agent.state import GraphState
from app.config import LLM_MODEL
from app.prompts.loader import load_agent_prompt
from app.prompts.rewrite import QUERY_REWRITE_PROMPT
from app.services.database import search_chunks
from app.services.embeddings import get_openai_embedding
from app.services.llm import llm_client


# ============================================================
# EXTRAÇÃO DE CONTEÚDO
# ============================================================

def extract_content_node(state: GraphState):

    user_input = state.get("question", "").strip()
    url_match = re.search(r'https?://[^\s]+', user_input)

    if url_match:

        url = url_match.group(0)
        print(f"URL detectada: {url}. Fazendo web scraping...")

        try:

            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
            }

            response = requests.get(
                url,
                headers=headers,
                timeout=10
            )

            response.raise_for_status()

            soup = BeautifulSoup(
                response.text,
                "html.parser"
            )

            for element in soup(
                ["script", "style", "nav", "footer", "header", "aside"]
            ):
                element.extract()

            scraped_text = soup.get_text(
                separator=" ",
                strip=True
            )

            extra_comment = user_input.replace(url, "").strip()

            if extra_comment:

                final_content = (
                    f"Alegacão do Usuário: {extra_comment}\n\n"
                    f"Conteúdo extraído da URL:\n{scraped_text}"
                )

            else:

                final_content = scraped_text

            return {"question": final_content[:5000]}

        except Exception as e:

            print(f"Erro ao acessar o link ({e}). Usando o texto bruto enviado.")

            return {"question": user_input}

    else:

        print("Texto puro detectado. Enviando direto para análise da IA...")

        return {"question": user_input}


# ============================================================
# QUERY REWRITING
# ============================================================

def contextualize_question(state: GraphState):

    question = state["question"]
    history = state.get("messages", [])

    print()
    print("[LANGGRAPH] contextualize_question")

    prompt = QUERY_REWRITE_PROMPT

    # ========================================================
    # PREPARAÇÃO DO HISTÓRICO
    # ========================================================

    recent_history = history[-6:]

    history_parts = []

    for message in recent_history:

        message_type = getattr(message, "type", "")
        content = getattr(message, "content", str(message))

        if message_type == "human":

            role = "Usuário"

        elif message_type == "ai":

            role = "Assistente"

        else:

            continue

        history_parts.append(f"{role}: {content}")

    history_text = "\n".join(history_parts)

    if not history_text:

        history_text = "Não existe histórico de conversa."

    # ========================================================
    # CONSTRUÇÃO DAS MENSAGENS
    # ========================================================

    messages = [

        SystemMessage(content=prompt),

        HumanMessage(
            content=json.dumps(
                {
                    "historico": history_text,
                    "pergunta_atual": question
                },
                ensure_ascii=False
            )
        )
    ]

    # ========================================================
    # QUERY REWRITING
    # ========================================================

    try:

        response = llm_client.invoke(messages)

        if isinstance(response.content, str):

            retrieval_question = response.content.strip()

        else:

            retrieval_question = ""

    except Exception as e:

        print(f"Erro no Query Rewriting: {e}")

        retrieval_question = question

    # ========================================================
    # GUARDRAILS DETERMINÍSTICOS
    # ========================================================

    invalid_markers = [

        "VEREDITO SOBRE O CONTEÚDO",
        "CONFIABILIDADE DA NOTÍCIA",
        "JUSTIFICATIVA",
        "VERACIDADE DO CONTEÚDO",
        "FONTES:"
    ]

    invalid_response = any(
        marker in retrieval_question.upper()
        for marker in invalid_markers
    )

    too_long = (
        len(retrieval_question)
        > max(500, len(question) * 3)
    )

    empty_response = not retrieval_question.strip()

    if invalid_response or too_long or empty_response:

        print("Query Rewriting produziu uma saída inválida.")
        print("Utilizando a pergunta original.")

        retrieval_question = question

    # ========================================================
    # LOGS
    # ========================================================

    print("\n========================================")
    print("QUERY REWRITING")
    print("========================================")

    print(f"Pergunta original: {question}")
    print(f"Pergunta otimizada: {retrieval_question}")
    print(f"Pergunta modificada: {retrieval_question != question}")

    print("========================================")

    return {
        "retrieval_question": retrieval_question
    }


# ============================================================
# RECUPERAÇÃO DE DOCUMENTOS
# ============================================================

def retrieve_documents(state: GraphState):

    question = state["question"]
    retrieval_question = state["retrieval_question"]

    print("\n[LANGGRAPH] retrieve_documents")

    print(f"Buscando documentos para: {retrieval_question}")

    query_embedding = get_openai_embedding(retrieval_question)

    relevant_chunks = search_chunks(query_embedding)

    print(f"Chunks recuperados: {len(relevant_chunks)}")

    for i, chunk in enumerate(relevant_chunks, start=1):

        print(f"\nDocumento {i}")

        print(f"Similaridade: {chunk['similarity']:.4f}")

    return {

        "relevant_chunks": relevant_chunks,
        "messages": [question]

    }


# ============================================================
# GERAÇÃO DA RESPOSTA
# ============================================================

def generate_response(state: GraphState):

    question = state["question"]
    relevant_chunks = state["relevant_chunks"]

    print("\n[LANGGRAPH] generate_response")

    if not relevant_chunks:

        return {
            "answer": (
                "Não encontrei informações suficientes "
                "nas notícias disponíveis para responder "
                "à pergunta."
            )
        }

    context_parts = []

    for i, chunk in enumerate(relevant_chunks, start=1):

        metadata = chunk.get("metadata", {})

        titulo = chunk.get("titulo", "")
        data = metadata.get("data", "")
        url = metadata.get("url", "")

        source_info = ""

        if titulo:

            source_info += f"Título: {titulo}\n"

        if data:

            source_info += f"Data: {data}\n"

        if url:

            source_info += f"URL: {url}\n"

        context_parts.append(
            f"""
                    --- TRECHO {i} ---

                    {source_info}

                    Conteúdo do trecho:

                    {chunk["text"]}

                    Similaridade:

                    {chunk["similarity"]:.4f}
                    """
        )

    context = "\n".join(context_parts)

    prompt = load_agent_prompt()

    print(f"\n[OPENROUTER] Modelo: {LLM_MODEL}")

    current_input = json.dumps(
        {
            "pergunta_do_usuario": question,
            "contexto_dos_documentos": (
                context or "Nenhum trecho recuperado."
            )
        },
        ensure_ascii=False
    )

    print("\n" + "=" * 60)
    print("CONTEXTO ENVIADO À LLM PELO RAG")
    print("=" * 60)

    print("PERGUNTA DO USUÁRIO:")
    print(question)

    print("\nDOCUMENTOS RECUPERADOS:")
    print(context)

    print("=" * 60 + "\n")

    history = state.get("messages", [])

    if (
        history
        and getattr(history[-1], "type", "") == "human"
        and history[-1].content == question
    ):

        history = history[:-1]

    messages = [

        SystemMessage(content=prompt),
        *history,
        HumanMessage(content=current_input)

    ]

    response = llm_client.invoke(messages)

    return {

        "answer": response.content,
        "messages": [response]

    }