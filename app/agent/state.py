from typing import Annotated, Any, Dict, List, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class GraphState(TypedDict):

    question: str
    retrieval_question: str
    site_content: str
    messages: Annotated[list[AnyMessage], add_messages]
    relevant_chunks: List[Dict[str, Any]]
    answer: str