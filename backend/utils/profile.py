import re

_EXPLICIT_NAME_RE = re.compile(
    r'^\s*(?:hi|hello|hey)?[\s,!.]*(?:my name is|i am|i\'m|im|call me|this is|name is)\s+([A-Za-z][A-Za-z\'\-]{1,29}(?:\s+[A-Za-z][A-Za-z\'\-]{1,29})?)\s*[.!]*$',
    re.IGNORECASE,
)
_BARE_NAME_RE = re.compile(
    r'^\s*([A-Za-z][A-Za-z\'\-]{1,24}(?:\s+[A-Za-z][A-Za-z\'\-]{1,24})?)\s*[.!]*$'
)
_MEDICAL_OR_COMMAND_WORDS = frozenset({
    'hi', 'hello', 'hey', 'help', 'search', 'find', 'analyze', 'check', 'explain',
    'what', 'why', 'how', 'when', 'where', 'who', 'yes', 'no', 'ok', 'okay',
    'pain', 'fever', 'cough', 'cold', 'headache', 'diabetes', 'blood', 'xray', 'x-ray',
    'mri', 'ct', 'scan', 'report', 'test', 'medicine', 'prescription', 'symptom',
    'symptoms', 'doctor', 'health', 'heart', 'lung', 'skin', 'rash', 'cancer',
    'infection', 'tablet', 'dose', 'dosage', 'bp', 'sugar', 'thyroid', 'anemia',
})


def extract_user_name(text: str, awaiting_name: bool = False) -> str | None:
    """Extract a user's name from an introduction or bare name reply."""
    if not text or len(text) > 80:
        return None
    stripped = text.strip()
    if '?' in stripped:
        return None

    explicit = _EXPLICIT_NAME_RE.match(stripped)
    if explicit:
        candidate = explicit.group(1).strip()
        words = [w.lower() for w in candidate.split()]
        if not any(w in _MEDICAL_OR_COMMAND_WORDS for w in words):
            return " ".join(w.capitalize() for w in candidate.split())

    if awaiting_name:
        bare = _BARE_NAME_RE.match(stripped)
        if bare:
            candidate = bare.group(1).strip()
            words = [w.lower() for w in candidate.split()]
            if not any(w in _MEDICAL_OR_COMMAND_WORDS for w in words):
                return " ".join(w.capitalize() for w in candidate.split())
    return None
