"""Rule-based extractor for action items, owners, and due dates."""

from dataclasses import dataclass
import re

from notes_summarizer.preprocessing.segmenter import Segment

_CHECKBOX_RE = re.compile(r"^\[([ xX])\]\s*(.+)$")
_TODO_PREFIX_RE = re.compile(r"^(?:TODO|ACTION|TASK)\s*[:\-]\s*(.+)$", re.IGNORECASE)
_ACTION_PHRASE_RE = re.compile(
    r"\b(?:need to|needs to|must|will|follow up|remind me|have to|should)\b",
    re.IGNORECASE,
)

_OWNER_COLON_RE = re.compile(r"^([A-Z][a-z]{1,25})\s*:\s+(.+)$")
_OWNER_VERB_RE = re.compile(
    r"\b([A-Z][a-z]{1,25})\s+(?:will|needs to|need to|must|should|has to|have to)\b"
)

_NON_OWNER_WORDS: frozenset[str] = frozenset(
    {
        "We",
        "They",
        "You",
        "He",
        "She",
        "It",
        "The",
        "This",
        "That",
        "These",
        "Those",
        "Team",
        "Everyone",
        "Somebody",
        "Someone",
        "Remember",
        "Follow",
        "Must",
        "Need",
        "Needs",
        "Todo",
        "Action",
    }
)

_DUE_DATE_RE = re.compile(
    r"\b(?:"
    r"(?:by|before|on|due)\s+(?:"
    r"(?:next\s+)?(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)"
    r"|tomorrow|today|tonight|this weekend|next week"
    r"|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"
    r"|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}"
    r"|\d{4}-\d{2}-\d{2}"
    r")"
    r"|tomorrow(?:\s+(?:morning|afternoon|evening))?"
    r"|this\s+weekend"
    r"|next\s+week"
    r")\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ActionItem:
    """Structured representation of a detected action item."""

    task: str
    owner: str | None
    due_date: str | None
    completed: bool
    line_number: int
    source_lines: tuple[int, ...]


def _extract_owner(text: str) -> str | None:
    """Extract a likely person name acting as owner, if present."""
    colon_match = _OWNER_COLON_RE.match(text)
    if colon_match:
        candidate = colon_match.group(1)
        if candidate not in _NON_OWNER_WORDS:
            return candidate

    verb_match = _OWNER_VERB_RE.search(text)
    if verb_match:
        candidate = verb_match.group(1)
        if candidate not in _NON_OWNER_WORDS:
            return candidate

    return None


def _extract_due_date(text: str) -> str | None:
    """Extract a due date phrase such as 'by Friday', 'tomorrow', or 'by 12 Dec'."""
    match = _DUE_DATE_RE.search(text)
    if match:
        return match.group(0).strip()
    return None


def extract_action_items(segments: list[Segment]) -> list[ActionItem]:
    """Extract structured ActionItem objects from segmented notes.

    Args:
        segments: Preprocessed note segments.

    Returns:
        List of ActionItem objects with task, owner, due_date, and source lines.
    """
    items: list[ActionItem] = []

    for seg in segments:
        if seg.is_heading:
            continue

        raw_text = seg.text.strip()
        if not raw_text:
            continue

        completed = False
        task_text = raw_text
        is_action = False

        cb_match = _CHECKBOX_RE.match(raw_text)
        if cb_match:
            completed = cb_match.group(1).lower() == "x"
            task_text = cb_match.group(2).strip()
            is_action = True
        else:
            todo_match = _TODO_PREFIX_RE.match(raw_text)
            if todo_match:
                task_text = todo_match.group(1).strip()
                is_action = True
            elif _ACTION_PHRASE_RE.search(raw_text):
                is_action = True

        if not is_action or not task_text:
            continue

        owner = _extract_owner(task_text)
        due_date = _extract_due_date(task_text)

        items.append(
            ActionItem(
                task=task_text,
                owner=owner,
                due_date=due_date,
                completed=completed,
                line_number=seg.line_number,
                source_lines=seg.source_lines,
            )
        )

    return items
