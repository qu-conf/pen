"""Lines of a text that may refer to a venue, for checking a page's mentions against.

The scan is deliberately loose: it over-reports so that a miner's reading can be checked
against every candidate, and each hit is either a mention or plainly not one. It never decides
what is a venue."""

import re

ACRONYM_YEAR = re.compile(
    r"\b[A-Z][A-Za-z&+-]*[A-Z][A-Za-z&+-]*(?:[ -]?(?:19|20)\d{2}|\s?['’]\d{2})\b")
WORDS = re.compile(
    r"\b(?:Conference|Symposium|Workshop|Proceedings|Proc\.|Colloquium|Congress|Summit|Meeting|"
    r"Annual|International|Track|Keynote|Tutorial|Accepted at|Appeared in|Presented at|"
    r"co-located|colocated)\b", re.I)
URLS = re.compile(
    r"(?:usenix\.org/conference|dl\.acm\.org|ieeexplore\.ieee\.org|openreview\.net|neurips\.cc|"
    r"nips\.cc|icml\.cc|iclr\.cc|proceedings\.mlr\.press|aclanthology\.org|link\.springer\.com|"
    r"drops\.dagstuhl\.de|lipics|researchr\.org|sigplan\.org|sigops\.org|vldb\.org|"
    r"easychair\.org|dblp\.org/db/conf|doi\.org/10\.)\S*", re.I)


def scan(text):
    """[(line number, hits)] for every line with at least one candidate."""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        hits = []
        for rx in (ACRONYM_YEAR, URLS, WORDS):
            hits += [m.group(0) for m in rx.finditer(line)]
        if hits:
            out.append((n, list(dict.fromkeys(hits))))
    return out
