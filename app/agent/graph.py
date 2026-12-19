from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from app.agent.state import GraphState
from app.agent.nodes import (
    extract_content_node,
    contextualize_question,
    retrieve_documents,
    generate_response,
)


config = {"configurable": {"thread_id": "1"}}

checkpointer = InMemorySaver()

workflow = StateGraph(GraphState)

# Nós
workflow.add_node("verify_input", extract_content_node)
workflow.add_node("contextualize_question", contextualize_question)
workflow.add_node("retrieve_documents", retrieve_documents)
workflow.add_node("generate_response", generate_response)

# Conexões
workflow.add_edge(START, "verify_input")
workflow.add_edge("verify_input", "contextualize_question")
workflow.add_edge("contextualize_question", "retrieve_documents")
workflow.add_edge("retrieve_documents", "generate_response")
workflow.add_edge("generate_response", END)

# Compilar o grafo
graph = workflow.compile(checkpointer=checkpointer)