"""Buscador local de preguntas frecuentes, sin dependencias externas."""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import sys
import unicodedata

DEFAULT_KNOWLEDGE_BASE = Path(__file__).with_name("data") / "faq.json"
STOP_WORDS = frozenset(
    "a al como con cual de del donde el en es la las lo los me mi para por puedo "
    "que se si un una y yo".split()
)
MIN_SCORE = 0.28
MIN_MARGIN = 0.05
MIN_COVERAGE = 0.45
FALLBACK = (
    "No encontré una respuesta fiable. Reformula con detalles del servicio "
    "o consulta a la biblioteca."
)


@dataclass(frozen=True)
class Entry:
    id: str
    question: str
    keywords: tuple[str, ...]
    answer: str


@dataclass(frozen=True)
class Match:
    entry: Entry | None
    score: float
    margin: float
    coverage: float
    shared_terms: tuple[str, ...]
    reason: str


def tokenize(value: str) -> list[str]:
    """Convierte variantes acentuadas/capitalizadas a términos comparables."""
    decomposed = unicodedata.normalize("NFKD", value.casefold())
    folded = "".join(char for char in decomposed if not unicodedata.combining(char))
    return [
        word
        for word in re.findall(r"[^\W_]+", folded)
        if word not in STOP_WORDS and len(word) > 1
    ]


def _required_string(record: dict, key: str, position: int) -> str:
    value = record.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Entrada {position}: {key} debe contener texto.")
    return value.strip()


def load_entries(path: Path) -> list[Entry]:
    records = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(records, list) or not records:
        raise ValueError("La base debe contener una lista JSON no vacía.")
    entries = []
    used_ids: set[str] = set()
    for position, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            raise ValueError(f"Entrada {position}: se esperaba un objeto.")
        entry_id = _required_string(record, "id", position)
        if entry_id in used_ids:
            raise ValueError(f"Entrada {position}: identificador duplicado: {entry_id}")
        used_ids.add(entry_id)
        question = _required_string(record, "question", position)
        answer = _required_string(record, "answer", position)
        keywords = record.get("keywords", [])
        if not isinstance(keywords, list) or any(
            not isinstance(keyword, str) or not keyword.strip() for keyword in keywords
        ):
            raise ValueError(f"Entrada {position}: keywords debe ser una lista de textos.")
        if not tokenize(" ".join([question, *keywords])):
            raise ValueError(f"Entrada {position}: faltan términos que se puedan indexar.")
        entries.append(Entry(entry_id, question, tuple(keywords), answer))
    return entries


def unit_vector(counts: Counter[str], idf: dict[str, float]) -> dict[str, float]:
    weights = {
        term: (1 + math.log(count)) * idf[term]
        for term, count in counts.items()
        if term in idf
    }
    norm = math.sqrt(sum(weight**2 for weight in weights.values()))
    return {term: weight / norm for term, weight in weights.items()}


class FAQIndex:
    def __init__(self, entries: list[Entry]) -> None:
        if not entries:
            raise ValueError("No hay preguntas para indexar.")
        documents = [
            Counter(tokenize(" ".join([entry.question, *entry.keywords])))
            for entry in entries
        ]
        frequencies: Counter[str] = Counter(
            term for document in documents for term in document
        )
        self.idf = {
            term: math.log((1 + len(entries)) / (1 + frequency)) + 1
            for term, frequency in frequencies.items()
        }
        self.documents = [
            (entry, unit_vector(document, self.idf))
            for entry, document in zip(entries, documents)
        ]

    def retrieve(self, question: str) -> Match:
        counts = Counter(tokenize(question))
        query = unit_vector(counts, self.idf)
        if not query:
            return Match(None, 0, 0, 0, (), "sin vocabulario compartido")

        candidates = []
        for entry, document in self.documents:
            shared_terms = tuple(sorted(query.keys() & document.keys()))
            score = sum(query[term] * document[term] for term in shared_terms)
            candidates.append((score, entry, shared_terms))
        candidates.sort(key=lambda result: (-result[0], result[1].id))
        score, entry, shared_terms = candidates[0]
        margin = score - (candidates[1][0] if len(candidates) > 1 else 0)
        coverage = len(shared_terms) / len(counts)
        if (
            score < MIN_SCORE
            or coverage < MIN_COVERAGE
            or len(shared_terms) < min(2, len(counts))
        ):
            return Match(None, score, margin, coverage, shared_terms, "evidencia insuficiente")
        if margin < MIN_MARGIN:
            return Match(None, score, margin, coverage, shared_terms, "pregunta ambigua")
        return Match(entry, score, margin, coverage, shared_terms, "coincidencia aceptada")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Consulta una base local de preguntas frecuentes.")
    parser.add_argument("question", metavar="PREGUNTA", help="pregunta entre comillas")
    parser.add_argument("--base", type=Path, default=DEFAULT_KNOWLEDGE_BASE, help="ruta a otra base JSON")
    parser.add_argument("--explicar", action="store_true", help="muestra métricas de recuperación")
    args = parser.parse_args(argv)
    try:
        index = FAQIndex(load_entries(args.base))
    except (OSError, ValueError) as error:
        print(f"No se pudo cargar la base: {error}", file=sys.stderr)
        return 2

    match = index.retrieve(args.question)
    print(match.entry.answer if match.entry else FALLBACK)
    if args.explicar:
        terms = ", ".join(match.shared_terms) or "ninguno"
        entry = match.entry.id if match.entry else "ninguna"
        print(
            f"Coincidencia: {entry} · similitud: {match.score:.3f} · "
            f"margen: {match.margin:.3f} · cobertura: {match.coverage:.0%}"
        )
        print(f"Términos: {terms} · decisión: {match.reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
