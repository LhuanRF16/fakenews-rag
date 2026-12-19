import json

import psycopg

from pgvector.psycopg import register_vector

from app.config import DB_URI, EMBEDDING_DIMENSIONS, TOP_K


# ============================================================
# CONEXÃO COM POSTGRESQL
# ============================================================

print("\n========================================")
print("CONECTANDO AO POSTGRESQL")
print("========================================")

conn = psycopg.connect(DB_URI, autocommit=True)

print("PostgreSQL conectado com sucesso!")


# ============================================================
# CONFIGURAÇÃO DO PGVECTOR
# ============================================================

conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")

register_vector(conn)

print("pgvector configurado com sucesso!")


# ============================================================
# TABELA ARTICLES
# ============================================================

print("\n========================================")
print("CONFIGURANDO TABELA ARTICLES")
print("========================================")

conn.execute(
    """
    CREATE TABLE IF NOT EXISTS articles (
        id VARCHAR(255) PRIMARY KEY,
        source_id VARCHAR(255),
        titulo TEXT,
        texto TEXT NOT NULL,
        metadata JSONB,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

        CONSTRAINT valid_url_hash
        CHECK (id ~ '^[0-9a-f]{64}$')
    );
    """
)

print("Tabela articles configurada!")


# ============================================================
# TABELA ARTICLE_CHUNKS
# ============================================================

print("\n========================================")
print("CONFIGURANDO TABELA ARTICLE_CHUNKS")
print("========================================")

conn.execute(
    f"""
    CREATE TABLE IF NOT EXISTS article_chunks (
        id BIGSERIAL PRIMARY KEY,

        article_id VARCHAR(255) NOT NULL,
        chunk_index INTEGER NOT NULL,
        text TEXT NOT NULL,
        embedding VECTOR({EMBEDDING_DIMENSIONS}) NOT NULL,

        CONSTRAINT fk_article
            FOREIGN KEY (article_id)
            REFERENCES articles(id)
            ON DELETE CASCADE
            ON UPDATE CASCADE,

        CONSTRAINT unique_article_chunk
            UNIQUE (article_id, chunk_index)
    );
    """
)

print("Tabela article_chunks configurada!")


# ============================================================
# ÍNDICE HNSW
# ============================================================

print("\n========================================")
print("CONFIGURANDO ÍNDICE PGVECTOR")
print("========================================")

conn.execute(
    """
    CREATE INDEX IF NOT EXISTS article_chunks_embedding_idx

    ON article_chunks

    USING hnsw (embedding vector_cosine_ops);
    """
)

print("Índice HNSW configurado!")


# ============================================================
# VERIFICAR SE A NOTÍCIA EXISTE
# ============================================================

def article_exists(article_id):

    with conn.cursor() as cur:

        cur.execute(
            """
            SELECT 1
            FROM articles
            WHERE id = %s
            LIMIT 1;
            """,
            (article_id,)
        )

        return cur.fetchone() is not None


# ============================================================
# INSERIR NOTÍCIA
# ============================================================

def insert_article(article_id, source_id, titulo, texto, metadata):

    conn.execute(
        """
        INSERT INTO articles (
            id,
            source_id,
            titulo,
            texto,
            metadata
        )

        VALUES (%s, %s, %s, %s, %s)

        ON CONFLICT (id)
        DO NOTHING;
        """,
        (
            article_id,
            source_id,
            titulo,
            texto,
            json.dumps(metadata)
        )
    )


# ============================================================
# INSERIR CHUNK
# ============================================================

def insert_article_chunk(article_id, chunk_index, chunk, embedding):

    conn.execute(
        """
        INSERT INTO article_chunks (
            article_id,
            chunk_index,
            text,
            embedding
        )

        VALUES (%s, %s, %s, %s)

        ON CONFLICT (article_id, chunk_index)
        DO NOTHING;
        """,
        (
            article_id,
            chunk_index,
            chunk,
            embedding
        )
    )


# ============================================================
# BUSCA VETORIAL
# ============================================================

def search_chunks(query_embedding):

    with conn.cursor() as cur:

        cur.execute(
            """
            WITH resultados AS (

                SELECT
                    ac.id,
                    ac.article_id,
                    ac.chunk_index,
                    ac.text,

                    ac.embedding <=> %s::vector AS distance,

                    1 - (
                        ac.embedding <=> %s::vector
                    ) AS similarity,

                    a.titulo,
                    a.metadata,
                    a.texto

                FROM article_chunks ac

                INNER JOIN articles a
                    ON a.id = ac.article_id

                ORDER BY
                    ac.embedding <=> %s::vector

                LIMIT %s
            )

            SELECT *
            FROM resultados

            ORDER BY
                (metadata->>'data')::timestamptz DESC

            LIMIT %s;
            """,
            (
                query_embedding,
                query_embedding,
                query_embedding,
                TOP_K,
                TOP_K
            )
        )

        rows = cur.fetchall()

    relevant_chunks = []

    for row in rows:

        relevant_chunks.append({
            "chunk_id": row[0],
            "article_id": row[1],
            "chunk_index": row[2],
            "text": row[3],
            "distance": row[4],
            "similarity": row[5],
            "titulo": row[6],
            "metadata": row[7] or {},
            "article_text": row[8]
        })

    return relevant_chunks