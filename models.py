from dataclasses import dataclass, field
from datetime import date


@dataclass
class ProcessedQuery:
    raw_text: str
    tokens: list[str]
    dates: list[date] = field(default_factory=list)
