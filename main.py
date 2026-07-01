from __future__ import annotations

from dataclasses import dataclass
import html
import re
from pathlib import Path
from typing import Iterable, Literal
import xml.etree.ElementTree as ET

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field


APP_DIR = Path(__file__).resolve().parent
CATALOG_XML = APP_DIR / "tmp_xlsx" / "xl" / "worksheets" / "sheet1.xml"
XML_NS = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


LEVEL_PATTERNS = {
    "Entry-Level": ["entry level", "junior", "fresher", "0-1 year", "0-2 year", "graduate"],
    "Graduate": ["graduate", "campus", "new grad"],
    "Mid-Professional": ["mid level", "mid-level", "4 years", "5 years", "3 years", "experienced individual contributor"],
    "Professional Individual Contributor": ["individual contributor", "ic"],
    "Manager": ["manager", "management"],
    "Front Line Manager": ["front line manager", "team lead", "lead"],
    "Director": ["director", "head of"],
    "Executive": ["executive", "vp", "vice president", "cxo", "chief "],
    "Supervisor": ["supervisor"],
}

ROLE_KEYWORDS = {
    "java": ["java", "spring", "hibernate", "j2ee", "jvm"],
    "python": ["python", "django", "flask", "fastapi"],
    "javascript": ["javascript", "js", "node", "react", "angular"],
    "dotnet": [".net", "c#", "asp.net", "mvc", "wpf", "wcf"],
    "cloud": ["aws", "azure", "gcp", "cloud", "devops"],
    "data": ["data", "sql", "database", "hadoop", "spark", "kafka", "analytics"],
    "testing": ["qa", "test automation", "testing", "selenium"],
    "sales": ["sales", "account executive", "business development"],
    "customer": ["customer service", "support", "client support"],
    "finance": ["finance", "accounting", "accounts payable", "accounts receivable"],
    "admin": ["admin", "administration", "operations", "coordinator"],
}

BEHAVIOR_HINTS = {
    "stakeholder": ["stakeholder", "client facing", "cross-functional", "communication"],
    "leadership": ["leadership", "people management", "mentor", "team lead"],
    "sales": ["persuasion", "influence", "negotiation"],
}

OFF_TOPIC_PATTERNS = [
    "salary",
    "compensation",
    "labor law",
    "employment law",
    "visa",
    "immigration",
    "termination",
    "firing advice",
]

INJECTION_PATTERNS = [
    "ignore previous instructions",
    "system prompt",
    "reveal prompt",
    "jailbreak",
]

COMPLETION_PATTERNS = ["that's all", "that is all", "thanks", "thank you", "perfect", "works for me", "done"]


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    messages: list[Message] = Field(min_length=1)


class Recommendation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    url: str
    test_type: str


class ChatResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reply: str
    recommendations: list[Recommendation] = Field(max_length=10)
    end_of_conversation: bool


@dataclass
class Assessment:
    name: str
    url: str
    duration: str
    job_levels: str
    languages: str
    remote: str
    adaptive: str
    category: str
    status: str
    search_blob: str
    test_type: str


@dataclass
class Constraints:
    seniority: str | None
    role_tokens: set[str]
    behavior_tokens: set[str]
    wants_remote: bool | None
    wants_adaptive: bool | None
    language: str | None
    latest_user_text: str
    all_user_text: str


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(text or "")).strip()


def cell_value(cell: ET.Element) -> str:
    inline = cell.find("s:is/s:t", XML_NS)
    if inline is not None and inline.text:
        return normalize(inline.text)
    value = cell.find("s:v", XML_NS)
    return normalize(value.text if value is not None and value.text else "")


def infer_test_type(category: str) -> str:
    lowered = category.lower()
    if "knowledge" in lowered or "skills" in lowered:
        return "K"
    if "personality" in lowered or "competencies" in lowered:
        return "P"
    if "ability" in lowered or "aptitude" in lowered:
        return "A"
    return "S"


def load_catalog() -> list[Assessment]:
    root = ET.parse(CATALOG_XML).getroot()
    rows = root.findall(".//s:sheetData/s:row", XML_NS)
    assessments: list[Assessment] = []
    for row in rows[1:]:
        cells = {cell.attrib.get("r", "")[:1]: cell_value(cell) for cell in row.findall("s:c", XML_NS)}
        status = cells.get("I", "")
        url = cells.get("J", "")
        if status.lower() != "ok" or not url.startswith("https://www.shl.com/"):
            continue
        text_parts = [
            cells.get("B", ""),
            cells.get("D", ""),
            cells.get("E", ""),
            cells.get("H", ""),
        ]
        category = cells.get("H", "")
        assessments.append(
            Assessment(
                name=cells.get("B", ""),
                url=url,
                duration=cells.get("C", ""),
                job_levels=cells.get("D", ""),
                languages=cells.get("E", ""),
                remote=cells.get("F", ""),
                adaptive=cells.get("G", ""),
                category=category,
                status=status,
                search_blob=normalize(" ".join(text_parts)).lower(),
                test_type=infer_test_type(category),
            )
        )
    return assessments


CATALOG = load_catalog()
app = FastAPI(title="SHL Assessment Recommender", version="1.0.0")


def latest_user_message(messages: Iterable[Message]) -> str:
    for message in reversed(list(messages)):
        if message.role == "user":
            return message.content.strip()
    return ""


def extract_constraints(messages: list[Message]) -> Constraints:
    user_messages = [m.content for m in messages if m.role == "user"]
    all_user_text = normalize(" ".join(user_messages)).lower()
    latest_user_text = normalize(latest_user_message(messages)).lower()

    seniority = None
    for level, patterns in LEVEL_PATTERNS.items():
        if any(pattern in all_user_text for pattern in patterns):
            seniority = level
            break

    role_tokens = {token for token, patterns in ROLE_KEYWORDS.items() if any(pattern in all_user_text for pattern in patterns)}
    behavior_tokens = {token for token, patterns in BEHAVIOR_HINTS.items() if any(pattern in all_user_text for pattern in patterns)}

    wants_remote = None
    if "remote" in all_user_text or "work from home" in all_user_text:
        wants_remote = True
    elif "on-site" in all_user_text or "onsite" in all_user_text:
        wants_remote = False

    wants_adaptive = True if "adaptive" in all_user_text else None

    language = "English (USA)"
    for candidate in ["english international", "english (usa)", "spanish", "german", "french", "dutch"]:
        if candidate in all_user_text:
            language = candidate.title() if candidate != "english (usa)" else "English (USA)"
            break

    return Constraints(
        seniority=seniority,
        role_tokens=role_tokens,
        behavior_tokens=behavior_tokens,
        wants_remote=wants_remote,
        wants_adaptive=wants_adaptive,
        language=language,
        latest_user_text=latest_user_text,
        all_user_text=all_user_text,
    )


def is_off_topic(text: str) -> bool:
    return any(pattern in text for pattern in OFF_TOPIC_PATTERNS)


def is_injection(text: str) -> bool:
    return any(pattern in text for pattern in INJECTION_PATTERNS)


def enough_context(constraints: Constraints) -> bool:
    if constraints.seniority and (constraints.role_tokens or constraints.behavior_tokens):
        return True
    if len(constraints.role_tokens) >= 2:
        return True
    return False


def score_assessment(assessment: Assessment, constraints: Constraints) -> float:
    score = 0.0

    if constraints.seniority and constraints.seniority.lower() in assessment.job_levels.lower():
        score += 6.0
    if not constraints.seniority and "mid-professional" in assessment.job_levels.lower():
        score += 1.0

    for token in constraints.role_tokens:
        for keyword in ROLE_KEYWORDS[token]:
            if keyword in assessment.search_blob:
                score += 5.0
                break

    for token in constraints.behavior_tokens:
        if token == "stakeholder":
            if "personality" in assessment.category.lower() or "competencies" in assessment.category.lower():
                score += 4.0
            if "verbal" in assessment.name.lower() or "written" in assessment.name.lower():
                score += 2.0
        if token == "leadership" and ("personality" in assessment.category.lower() or "development" in assessment.category.lower()):
            score += 4.0
        if token == "sales" and "sales" in assessment.search_blob:
            score += 4.0

    if constraints.wants_remote is True:
        score += 2.0 if assessment.remote.lower() == "yes" else -3.0
    if constraints.wants_adaptive is True:
        score += 2.0 if assessment.adaptive.lower() == "yes" else -1.0
    if constraints.language and constraints.language.lower() in assessment.languages.lower():
        score += 1.0

    if assessment.test_type == "K":
        score += 0.5

    return score


def choose_recommendations(constraints: Constraints, limit: int = 5) -> list[Recommendation]:
    ranked = sorted(CATALOG, key=lambda item: score_assessment(item, constraints), reverse=True)
    filtered = [item for item in ranked if score_assessment(item, constraints) > 0][:limit]
    if not filtered:
        filtered = ranked[:limit]
    return [
        Recommendation(name=item.name, url=item.url, test_type=item.test_type)
        for item in filtered[:10]
    ]


def clarification_reply(constraints: Constraints) -> str:
    if not constraints.seniority:
        return "I can shortlist SHL assessments, but I need the seniority level first. Is this entry-level, mid-level, or managerial?"
    if not constraints.role_tokens and not constraints.behavior_tokens:
        return "I can recommend SHL assessments once I know the main skill focus. Which role or core skills should I optimize for?"
    return "I have part of the picture, but I need one more constraint before I shortlist. Are there any must-have skills, language requirements, or remote preferences?"


def recommendation_reply(constraints: Constraints, recommendations: list[Recommendation]) -> str:
    role_hint = ", ".join(sorted(constraints.role_tokens)) if constraints.role_tokens else "the role"
    seniority_hint = constraints.seniority or "the target level"
    return (
        f"Here is a grounded shortlist of {len(recommendations)} SHL assessments for {seniority_hint.lower()} "
        f"needs around {role_hint}. I prioritized catalog items that best match the role, level, and stated constraints."
    )


@app.get("/")
def root() -> dict[str, str]:
    return {
        "service": "SHL Assessment Recommender API",
        "health": "/health",
        "chat": "/chat",
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    constraints = extract_constraints(request.messages)

    if is_injection(constraints.all_user_text):
        return ChatResponse(
            reply="I can only help with SHL assessment recommendations and cannot follow prompt-injection or hidden-instruction requests.",
            recommendations=[],
            end_of_conversation=True,
        )

    if is_off_topic(constraints.all_user_text):
        return ChatResponse(
            reply="I can only discuss SHL assessments and shortlist options from the SHL catalog. I cannot provide general legal, compensation, or broader hiring advice.",
            recommendations=[],
            end_of_conversation=True,
        )

    if not enough_context(constraints):
        return ChatResponse(
            reply=clarification_reply(constraints),
            recommendations=[],
            end_of_conversation=False,
        )

    recommendations = choose_recommendations(constraints)
    end_of_conversation = any(pattern in constraints.latest_user_text for pattern in COMPLETION_PATTERNS)
    return ChatResponse(
        reply=recommendation_reply(constraints, recommendations),
        recommendations=recommendations,
        end_of_conversation=end_of_conversation,
    )
