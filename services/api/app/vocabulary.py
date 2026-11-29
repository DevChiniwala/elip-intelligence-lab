"""Versioned, original vocabulary. Equivalences are explicit, never vector guesses."""

import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

STOP = set(
    "a an the i me my we our you your what when where did do does said say about tell remember recall want would like have has had is are was were to for of and or with using in on at as by it this that more too also only prefer please go".split()
)


@lru_cache(maxsize=1)
def catalog() -> dict:
    return json.loads((Path(__file__).parent / "data/career-vocabulary.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def identity() -> str:
    return hashlib.sha256(json.dumps(catalog(), sort_keys=True).encode()).hexdigest()


@lru_cache(maxsize=1)
def patterns():
    entries = []
    for concept in catalog()["concepts"]:
        for alias in concept["aliases"]:
            pattern = re.compile(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])", re.I)
            entries.append((len(alias), concept, alias, pattern))
    return sorted(entries, key=lambda row: -row[0])


@lru_cache(maxsize=8192)
def find(text: str, kind: str | None = None, contextual: bool = True) -> tuple[dict, ...]:
    found, occupied = {}, []
    for _, concept, alias, pattern in patterns():
        if kind and concept["kind"] != kind:
            continue
        if (
            contextual
            and alias.lower() in {"go", "c", "r", "sf", "ts", "js"}
            and not re.search(
                r"\b(?:using|skills?|stack|languages?|programming|learning|know|experience with|engineer in|coding|with)\b",
                text,
                re.I,
            )
        ):
            continue
        for match in pattern.finditer(text):
            if any(match.start() < end and match.end() > start for start, end in occupied):
                continue
            found[concept["id"]] = {
                **concept,
                "matched_text": match[0],
                "start": match.start(),
                "end": match.end(),
            }
            occupied.append((match.start(), match.end()))
    return tuple(sorted(found.values(), key=lambda row: row["start"]))


def normalize(value: str, kind: str) -> str:
    text = " ".join(value.strip().lower().split())
    for concept in catalog()["concepts"]:
        if concept["kind"] == kind and text in [a.lower() for a in concept["aliases"]]:
            return concept["value"]
    return text


def terms(text: str) -> set[str]:
    raw = {
        token.rstrip(".")
        for token in re.findall(r"[a-z0-9]+(?:[.+#][a-z0-9+#]*)*", text.lower())
        if token not in STOP and len(token) > 1
    }
    return raw | {
        "concept_" + c["id"].replace(":", "_").replace(" ", "_") for c in find(text, contextual=True)
    }


def query_terms(text: str) -> set[str]:
    return terms(text) | {
        "concept_" + c["id"].replace(":", "_").replace(" ", "_") for c in find(text, contextual=False)
    }


def equivalent_overlap(left: str, right: str, kind: str = "skill") -> bool:
    left_ids = {c["id"] for c in find(left, kind, contextual=False)}
    right_ids = {c["id"] for c in find(right, kind, contextual=False)}
    return (
        bool(left_ids & right_ids)
        if left_ids or right_ids
        else normalize(left, kind) == normalize(right, kind)
    )


def expand(text: str) -> str:
    return (
        text
        + " "
        + " ".join(c["value"] for c in find(text, contextual=False))
        + " "
        + " ".join(sorted(query_terms(text)))
    )


def local_embedding(text: str) -> list[float]:
    import math

    vector = [0.0] * 128
    for term in terms(text):
        digest = hashlib.sha256(term.encode()).digest()
        vector[int.from_bytes(digest[:2], "big") % 128] += 1 if digest[2] % 2 else -1
    norm = math.sqrt(sum(v * v for v in vector)) or 1
    return [v / norm for v in vector]
