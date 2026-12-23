from typing import Annotated, Any, Dict, List, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


def merge_skills(
    current: list[str],
    new: list[str]
) -> list[str]:

    return sorted(set(current + new))


class GraphState(TypedDict):

    question: str

    retrieval_question: str

    site_content: str

    messages: Annotated[list[AnyMessage], add_messages]

    relevant_chunks: List[Dict[str, Any]]

    answer: str

    active_skills: Annotated[list[str], merge_skills]