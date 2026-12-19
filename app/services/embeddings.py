from openai import OpenAI

from app.config import OPENAI_API_KEY, EMBEDDING_MODEL


openai_client = OpenAI(api_key=OPENAI_API_KEY)


def get_openai_embedding(text: str):

    response = openai_client.embeddings.create(
        input=text,
        model=EMBEDDING_MODEL
    )

    return response.data[0].embedding