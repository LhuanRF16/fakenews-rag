from typing import Annotated, Literal

from langchain_core.tools import tool, InjectedToolCallId
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from app.prompts.loader import load_skill


@tool
def carregar_habilidade(
    habilidade: Literal["VERIFICATION"],
    tool_call_id: Annotated[str, InjectedToolCallId]
) -> Command:
    """
    Ativa instruções especializadas para executar uma tarefa.

    VERIFICATION:
    Utilize para verificar afirmações, alegações, boatos,
    acontecimentos e avaliar a veracidade ou confiabilidade
    de notícias.
    """

    try:

        load_skill(habilidade)

    except (OSError, ValueError) as error:

        print(
            f"[SKILL] Erro ao carregar {habilidade}: {error}"
        )

        return Command(
            update={
                "messages": [
                    ToolMessage(
                        content=(
                            f"Não foi possível ativar "
                            f"a habilidade {habilidade}."
                        ),
                        name="carregar_habilidade",
                        tool_call_id=tool_call_id,
                    )
                ]
            }
        )

    print("\n" + "=" * 40)
    print("HABILIDADE ATIVADA")
    print("=" * 40)
    print(f"Habilidade: {habilidade}")
    print("=" * 40)

    return Command(
        update={
            "active_skills": [habilidade],
            "messages": [
                ToolMessage(
                    content=(
                        f"Habilidade {habilidade} ativada. "
                        "Utilize as instruções especializadas "
                        "adicionadas ao prompt de sistema."
                    ),
                    name="carregar_habilidade",
                    tool_call_id=tool_call_id,
                )
            ]
        }
    )