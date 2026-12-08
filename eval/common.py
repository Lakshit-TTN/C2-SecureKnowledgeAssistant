import re
from pathlib import Path

import yaml

from app.auth import Principal

EVAL_DIR = Path(__file__).resolve().parent
KEY_TO_TEAM = {"hr": "hr", "finance": "finance", "general": "general"}


def load_questions() -> list[dict]:
    return yaml.safe_load((EVAL_DIR / "questions.yaml").read_text(encoding="utf-8"))["questions"]


def principal_for(key_name: str) -> Principal:
    return Principal(team=KEY_TO_TEAM[key_name], key_id=f"eval-{key_name}")


def normalise(text: str) -> str:
    """Lowercase and strip thousands separators so '90,000' matches '90000'."""
    return re.sub(r"(?<=\d),(?=\d)", "", text.lower())


def chapter_of(section_id: str) -> str:
    return section_id.split(".")[0]
