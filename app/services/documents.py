import hashlib
import json

from app.config import CHUNK_SIZE, CHUNK_OVERLAP

from app.services.database import (
    article_exists,
    insert_article,
    insert_article_chunk
)

from app.services.embeddings import get_openai_embedding


# ============================================================
# DIVIDIR TEXTO EM CHUNKS
# ============================================================

def split_text(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP
):

    chunks = []
    start = 0

    while start < len(text):

        end = start + chunk_size

        chunk = text[start:end]

        if chunk.strip():

            chunks.append(chunk)

        start = end - chunk_overlap

    return chunks


# ============================================================
# GERAR IDENTIFICADOR DA NOTÍCIA
# ============================================================

def generate_article_id(url):

    url = url.strip(" ")

    return hashlib.sha256(url.encode("utf-8")).hexdigest()


# ============================================================
# INDEXAR NOTÍCIA
# ============================================================

def index_article(article):

    source_id = article.get("id")

    metadata = article.get("metadata", {}) or {}

    url = metadata.get("url")

    if not url or not url.strip(" "):

        print("Notícia sem URL. Indexação ignorada.")

        return

    article_id = generate_article_id(url)

    titulo = (
        article.get("titulo")
        or metadata.get("titulo")
        or ""
    )

    texto = article.get("texto", "") or ""

    if article_exists(article_id):

        print(f"Notícia já existe: {article_id}")

        return

    if not texto.strip():

        print(f"Notícia {article_id} não possui texto.")

        return

    print(f"\nNova notícia: {article_id}")
    print(f"Título: {titulo}")

    # Inserir notícia no banco

    insert_article(
        article_id,
        source_id,
        titulo,
        texto,
        metadata
    )

    # Dividir notícia em chunks

    chunks = split_text(texto)

    print(f"Total de chunks: {len(chunks)}")

    # Gerar embeddings e inserir chunks

    for chunk_index, chunk in enumerate(chunks):

        print(
            f"Gerando embedding "
            f"{chunk_index + 1}/{len(chunks)}..."
        )

        embedding_text = (
            f"Título: {titulo}\n\n"
            f"Conteúdo:\n{chunk}"
        )

        embedding = get_openai_embedding(embedding_text)

        insert_article_chunk(
            article_id,
            chunk_index,
            chunk,
            embedding
        )

    print(f"Notícia {article_id} indexada com sucesso!")


# ============================================================
# CARREGAR DOCUMENTOS DO JSON
# ============================================================

def load_documents_from_json(json_path):

    print("\n========================================")
    print("CARREGANDO NOTÍCIAS DO JSON")
    print("========================================")

    with open(json_path, "r", encoding="utf-8") as file:

        data = json.load(file)

    print(f"{len(data)} notícias encontradas.")

    return data


# ============================================================
# INDEXAR DOCUMENTOS
# ============================================================

def index_documents(documents):

    print("\n========================================")
    print("INICIANDO INDEXAÇÃO")
    print("========================================")

    for article in documents:

        try:

            index_article(article)

        except Exception as e:

            print("\nERRO AO INDEXAR NOTÍCIA:")
            print(e)

            print(f"ID da notícia: {article.get('id', 'desconhecido')}")

    print("\n========================================")
    print("INDEXAÇÃO FINALIZADA")
    print("========================================")