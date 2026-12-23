from app.config import (
    AGENT_DIR,
    AGENT_FILES,
    SKILLS_DIR,
    SKILL_FILES,
    LLM_MODEL,
)


def load_skill(skill_name: str) -> str:

    if skill_name not in SKILL_FILES:
        raise ValueError(
            f"Habilidade desconhecida: {skill_name}"
        )

    filename = SKILL_FILES[skill_name]

    path = SKILLS_DIR / filename

    content = path.read_text(
        encoding="utf-8"
    ).strip()

    if not content:
        raise ValueError(
            f"Habilidade vazia: {skill_name}"
        )

    return content.replace(
        "{LLM_MODEL}",
        LLM_MODEL
    )


def load_agent_prompt(
    active_skills: list[str] | None = None
) -> str:

    sections = []

    for filename in AGENT_FILES:

        path = AGENT_DIR / filename

        content = path.read_text(
            encoding="utf-8"
        ).strip()

        if not content:
            raise ValueError(
                f"Arquivo de configuração vazio: {filename}"
            )

        content = content.replace(
            "{LLM_MODEL}",
            LLM_MODEL
        )

        sections.append(content)

    active_skills = active_skills or []

    for skill_name in active_skills:

        sections.append(
            load_skill(skill_name)
        )

    sections.append(
        "Habilidades ativas nesta execução: "
        + (
            ", ".join(active_skills)
            if active_skills
            else "Nenhuma"
        )
    )

    return "\n\n---\n\n".join(sections)