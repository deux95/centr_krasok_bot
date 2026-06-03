from pathlib import Path


def load_company_knowledge(path: str) -> str:
    knowledge_path = Path(path)

    if not knowledge_path.exists():
        raise FileNotFoundError(f"Company knowledge file not found: {path}")

    return knowledge_path.read_text(encoding="utf-8").strip()