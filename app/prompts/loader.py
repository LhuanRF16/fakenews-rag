from app.config import AGENT_DIR, AGENT_FILES, LLM_MODEL


def load_agent_prompt():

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

        content = content.replace("{LLM_MODEL}", LLM_MODEL)

        sections.append(content)

    return "\n\n---\n\n".join(sections)