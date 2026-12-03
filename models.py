from dataclasses import dataclass, field
from datetime import date


@dataclass
class Intent:
    id: int
    name: str
    examples: list[str]
    query: str
    kind: str


@dataclass
class MatchResult:
    intent: Intent | None
    score: float


@dataclass
class ProcessedQuery:
    raw_text: str
    tokens: list[str]
    dates: list[date] = field(default_factory=list)


@dataclass
class Filters:
    categories: list[str] = field(default_factory=list)
    origins: list[str] = field(default_factory=list)
    dates: list[date] = field(default_factory=list)
    years: list[int] = field(default_factory=list)
