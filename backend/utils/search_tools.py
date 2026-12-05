from functools import lru_cache
import re
from urllib.parse import urlparse

from ..config.settings import TAVILY_API_KEY

_DIAG_HEADER_RE = re.compile(r'(?:Diagnosis|Diagnoses|Dg)', re.IGNORECASE)
_DIAG_ITEM_RE = re.compile(
    r'^\s*(?:[-*•]\s+)?(?:\*\*)?([A-Za-z0-9][A-Za-z0-9\s\-/()]*?)(?:\*\*)?(?:\s*\[[A-Za-z\s/]+\])?(?:\*\*)?\s*:'
)
_DIAG_EXCLUDED_TERMS = frozenset({
    'name', 'age', 'clinic', 'doctor', 'patient details', 'diagnosis', 'diagnoses', 'dg'
})


def clean_tavily_content(text: str) -> str:
    if not text:
        return ""
    cleaned = " ".join(text.split())
    if len(cleaned) > 220:
        return cleaned[:217] + "..."
    return cleaned


def extract_diagnoses_from_text(text: str) -> list:
    diagnoses = []
    in_diagnosis_section = False

    for line in text.split('\n'):
        cleaned_line = line.strip()
        if _DIAG_HEADER_RE.search(cleaned_line):
            in_diagnosis_section = True
            continue
        if in_diagnosis_section and (
            cleaned_line.startswith('##')
            or 'prescription' in cleaned_line.lower()
            or 'medication' in cleaned_line.lower()
        ):
            in_diagnosis_section = False

        if in_diagnosis_section:
            match = _DIAG_ITEM_RE.search(cleaned_line)
            if match:
                term = match.group(1).strip()
                if term and term.lower() not in _DIAG_EXCLUDED_TERMS:
                    diagnoses.append(term)
    return diagnoses


@lru_cache(maxsize=1)
def get_tavily_tool():
    if not TAVILY_API_KEY:
        return None
    from langchain_tavily import TavilySearch
    return TavilySearch(
        max_results=3,
        api_key=TAVILY_API_KEY,
        include_domains=["ncbi.nlm.nih.gov", "webmd.com", "mayoclinic.org"],
    )


def run_tavily_search(query: str) -> str:
    """Execute a search using cached TavilySearch and format results into markdown."""
    search_tool = get_tavily_tool()
    if not search_tool:
        return ""
    try:
        results_dict = search_tool.invoke({"query": query})
        results = results_dict.get("results") if isinstance(results_dict, dict) else []
        if not results:
            return ""

        parts = ["\n\n## 📚 Relevant Medical Literature & Studies\n"]
        for idx, res in enumerate(results, 1):
            content = clean_tavily_content(res.get("content", ""))
            url = res.get("url", "")
            domain = urlparse(url).netloc
            title = f"Clinical Study Reference {idx} ({domain})"
            parts.append(f"> \U0001f517 **[{title}]({url})**\n")
            parts.append(f"> * **Key Finding:** {content}\n")
        return "".join(parts).strip()
    except Exception as e:
        print(f"Tavily Search Error: {e}")
        return ""


def build_tavily_query(full_response: str, user_text: str) -> str:
    diagnoses = extract_diagnoses_from_text(full_response)
    if diagnoses:
        return f"clinical guidelines research {diagnoses[0]}"
    return f"medical study radiology diagnosis {user_text[:50]}"
