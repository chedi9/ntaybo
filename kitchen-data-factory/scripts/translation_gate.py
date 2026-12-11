#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline structural and narrow catalogue-identity gate for recipe translations.

A PASS means only that deterministic checks found no critical issue. It is not
proof of semantic accuracy, allergen safety, or publishability. Human review
remains mandatory. This tool never translates or modifies recipe/catalogue data.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

SCHEMA_VERSION = "1.0"
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
DEFAULT_CATALOGUE = PROJECT_ROOT / "data" / "ingredients" / "tunisian_ingredients_expanded.json"

UNITS: dict[str, tuple[re.Pattern[str], dict[str, tuple[str, ...]]]] = {
    "tbsp": (re.compile(r"\b(?:tablespoons?|tbsp|tbsps)\b", re.I), {
        "fr": ("cuillere a soupe", "cuilleres a soupe", "cas", "c a s", "cs"),
        "ar": ("ملعقة كبيرة", "ملعقه كبيره", "ملاعق كبيرة", "ملاعق كبيره", "ملعقتين كبيرتين"),
    }),
    "tsp": (re.compile(r"\b(?:teaspoons?|tsp|tsps)\b", re.I), {
        "fr": ("cuillere a cafe", "cuilleres a cafe", "cac", "c a c", "cc"),
        "ar": ("ملعقة صغيرة", "ملعقه صغيره", "ملاعق صغيرة", "ملاعق صغيره"),
    }),
    "kg": (re.compile(r"\b(?:kilograms?|kilos?|kg)\b", re.I), {"fr": ("kg", "kilo", "kilogramme"), "ar": ("كغ", "كيلو", "كلغ")}),
    "g": (re.compile(r"\b(?:grams?|grammes?|g)\b", re.I), {"fr": ("g", "gr", "gramme"), "ar": ("غ", "غرام", "جرام", "غم")}),
    "ml": (re.compile(r"\b(?:milliliters?|millilitres?|ml)\b", re.I), {"fr": ("ml", "millilitre"), "ar": ("مل", "ميليلتر", "ملل")}),
    "l": (re.compile(r"\b(?:liters?|litres?|l)\b", re.I), {"fr": ("l", "litre"), "ar": ("لتر",)}),
    "cup": (re.compile(r"\bcups?\b", re.I), {"fr": ("tasse", "verre"), "ar": ("كوب", "كاس", "كأس")}),
    "min": (re.compile(r"\b(?:minutes?|mins?)\b", re.I), {"fr": ("minute", "minutes", "min", "mn"), "ar": ("دقيقة", "دقيقه", "دقائق", "دقايق")}),
    "sec": (re.compile(r"\b(?:seconds?|secs?)\b", re.I), {"fr": ("seconde", "secondes", "sec"), "ar": ("ثانية", "ثانيه", "ثواني", "ثوان")}),
    "hour": (re.compile(r"\b(?:hours?|hrs?)\b", re.I), {"fr": ("heure", "heures", "h"), "ar": ("ساعة", "ساعه", "ساعات")}),
    "deg": (re.compile(r"(?:°\s*[cf]?|\bdegrees?\b)", re.I), {"fr": ("°", "degre", "degres"), "ar": ("°", "درجة", "درجه", "درجات")}),
}
NEG_SRC = re.compile(r"\b(?:do not|don't|never|without|avoid|no|not|cannot|can't|neither|nor)\b", re.I)
NEG_TGT = {
    "fr": re.compile(r"\b(?:ne|n'|pas|sans|jamais|aucun|aucune|ni|éviter|eviter)\b", re.I),
    "ar": re.compile(r"(?:لا|لم|لن|ليس|بدون|دون|عدم|تجنب|تجنّب)"),
}
NUMBER_RE = re.compile(r"(?<![\w])(?:\d+(?:[.,]\d+)?(?:\s*/\s*\d+)?|\d+\s*[-–]\s*\d+)(?![\w])")
FRACTIONS = {"½": "1/2", "⅓": "1/3", "⅔": "2/3", "¼": "1/4", "¾": "3/4", "⅛": "1/8"}
WORD_NUMBERS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10"}

def norm(value: str) -> str:
    """Unicode-normalize and make underscores, punctuation and whitespace equivalent."""
    value = unicodedata.normalize("NFKC", value or "").casefold()
    value = value.replace("_", " ").replace("’", "'")
    value = "".join(c for c in unicodedata.normalize("NFKD", value) if not unicodedata.combining(c))
    value = re.sub(r"[^\w\s']", " ", value, flags=re.UNICODE)
    return re.sub(r"\s+", " ", value).strip()

def forms_for(item: dict[str, Any], lang: str) -> set[str]:
    values: list[str] = []
    canonical = item.get("canonical_name")
    if canonical:
        values.append(str(canonical))
    aliases = item.get("aliases") or []
    values.extend(str(x) for x in aliases if x)
    name = item.get("name_ar" if lang == "ar" else "name_fr")
    if name:
        values.append(str(name))
    return {norm(x) for x in values if norm(x)}

class Catalogue:
    def __init__(self, items: list[dict[str, Any]], target_lang: str):
        self.target_lang = target_lang
        self.entries: list[tuple[str, str, set[str], set[str]]] = []
        for item in items:
            ident = str(item.get("id") or "")
            if not ident:
                continue
            source_forms = forms_for(item, "en")
            # The canonical_name/aliases fields may contain target aliases too;
            # target display name is explicitly added. Filter target forms to
            # avoid treating English canonical tokens as translated evidence.
            target_forms = {norm(str(x)) for x in (item.get("aliases") or []) if x}
            display = item.get("name_ar" if target_lang == "ar" else "name_fr")
            if display:
                target_forms.add(norm(str(display)))
            target_forms.discard("")
            self.entries.append((ident, str(item.get("canonical_name") or ident), source_forms, target_forms))

    @staticmethod
    def _contains(text: str, form: str) -> bool:
        # English/Latin names need token boundaries; Arabic needs substring
        # matching because clitics and orthographic variants are common.
        if re.search(r"[a-z]", form):
            return re.search(r"(?<!\w)" + re.escape(form) + r"(?!\w)", text) is not None
        return form in text

    def in_source(self, text: str) -> list[tuple[str, str, set[str]]]:
        source = norm(text)
        hits = []
        for ident, canonical, source_forms, target_forms in self.entries:
            matched = {f for f in source_forms if self._contains(source, f)}
            if matched:
                hits.append((ident, canonical, matched))
        return self._longest(hits)

    def in_target(self, text: str) -> list[tuple[str, str, set[str]]]:
        target = norm(text)
        hits = []
        for ident, canonical, source_forms, target_forms in self.entries:
            matched = {f for f in target_forms if self._contains(target, f)}
            if matched:
                hits.append((ident, canonical, matched))
        return self._longest(hits)

    @staticmethod
    def _longest(hits: list[tuple[str, str, set[str]]]) -> list[tuple[str, str, set[str]]]:
        # Suppress shorter forms only when they overlap a longer matched phrase.
        ordered = sorted(hits, key=lambda row: max((len(x) for x in row[2]), default=0), reverse=True)
        accepted: list[tuple[str, str, set[str]]] = []
        occupied: list[str] = []
        for row in ordered:
            forms = row[2]
            if any(short in long.split() and len(long) > len(short) for short in forms for long in occupied):
                continue
            accepted.append(row)
            occupied.extend(forms)
        return accepted

def number_tokens(text: str) -> list[str]:
    text = text or ""
    for glyph, replacement in FRACTIONS.items():
        text = text.replace(glyph, replacement)
    for word, replacement in WORD_NUMBERS.items():
        text = re.sub(rf"\b{word}\b", replacement, text, flags=re.I)
    return [re.sub(r"\s+", "", x.replace(",", ".")) for x in NUMBER_RE.findall(text)]

def finding(segment_id: str, code: str, severity: str, message: str) -> dict[str, str]:
    return {"segment_id": segment_id, "code": code, "severity": severity, "message": message}

def evaluate(payload: dict[str, Any], catalogue_items: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    source_lang = str(payload.get("source_lang", "en")).lower()
    target_lang = str(payload.get("target_lang", "")).lower()
    if source_lang != "en":
        raise ValueError("Version 1 supports English source text only.")
    if target_lang not in {"ar", "fr"}:
        raise ValueError("target_lang must be 'ar' or 'fr'.")
    source = payload.get("source_segments")
    candidates = payload.get("candidates")
    if not isinstance(source, list) or not isinstance(candidates, list):
        raise ValueError("source_segments and candidates must be JSON arrays.")
    findings: list[dict[str, str]] = []
    source_by_id: dict[str, dict[str, Any]] = {}
    for row in source:
        if not isinstance(row, dict) or not str(row.get("id", "")).strip():
            findings.append(finding("", "source_invalid_id", "critical", "Source segment has no valid id."))
            continue
        sid = str(row["id"])
        if sid in source_by_id:
            findings.append(finding(sid, "duplicate_source_id", "critical", f"Duplicate source id {sid!r}."))
        source_by_id[sid] = row
    candidate_by_id: dict[str, dict[str, Any]] = {}
    candidate_order: list[str] = []
    for row in candidates:
        if not isinstance(row, dict) or not str(row.get("id", "")).strip():
            findings.append(finding("", "candidate_invalid_id", "critical", "Candidate segment has no valid id."))
            continue
        sid = str(row["id"])
        candidate_order.append(sid)
        if sid in candidate_by_id:
            findings.append(finding(sid, "duplicate_id", "critical", f"Duplicate candidate id {sid!r}."))
        else:
            candidate_by_id[sid] = row
        if sid not in source_by_id:
            findings.append(finding(sid, "unexpected_segment", "critical", "Candidate id is absent from source."))
    for sid, src in source_by_id.items():
        cand = candidate_by_id.get(sid)
        if cand is None:
            findings.append(finding(sid, "missing_segment", "critical", "No candidate for this source segment."))
            continue
        original = str(src.get("text") or "").strip()
        translated = str(cand.get("text") or "").strip()
        if not translated:
            findings.append(finding(sid, "empty_translation", "critical", "Candidate translation is empty."))
            continue
        if not original:
            findings.append(finding(sid, "empty_source", "warning", "Source segment is empty."))
        src_nums, tgt_nums = number_tokens(original), number_tokens(translated)
        for token in src_nums:
            if token not in tgt_nums:
                findings.append(finding(sid, "number_missing", "critical", f"Source number {token} not found in candidate."))
        for token in tgt_nums:
            if token not in src_nums:
                findings.append(finding(sid, "number_added", "warning", f"Candidate has number {token} absent from source."))
        for unit, (pattern, translations) in UNITS.items():
            if pattern.search(original):
                equivalents = translations.get(target_lang, ())
                def unit_present(form: str) -> bool:
                    # Degree signs are punctuation and norm() removes them;
                    # preserve the literal symbol check rather than matching "".
                    if form == "°":
                        return "°" in translated
                    normalized_form = norm(form)
                    return bool(normalized_form) and normalized_form in norm(translated)
                if not any(unit_present(x) for x in equivalents):
                    findings.append(finding(sid, "unit_missing", "critical", f"Unit {unit!r} has no {target_lang} equivalent in candidate."))
        if NEG_SRC.search(original) and not NEG_TGT[target_lang].search(translated):
            findings.append(finding(sid, "negation_missing", "critical", "Source contains negation; no target-language negation marker found (heuristic)."))
        if len(translated) < max(3, int(len(original) * 0.18)):
            findings.append(finding(sid, "suspicious_shortness", "warning", "Candidate is unusually short compared with source."))
        if catalogue_items:
            cat = Catalogue(catalogue_items, target_lang)
            source_ings = cat.in_source(original)
            target_ings = cat.in_target(translated)
            source_ids = {x[0] for x in source_ings}
            target_ids = {x[0] for x in target_ings}
            for ident, canonical, forms in source_ings:
                if ident not in target_ids:
                    findings.append(finding(sid, "ingredient_identity", "critical", f"Source ingredient {canonical!r} has no known {target_lang} name in candidate."))
            for ident, canonical, forms in target_ings:
                if ident not in source_ids:
                    findings.append(finding(sid, "unexpected_ingredient", "warning", f"Candidate names {canonical!r}, which is not in the source catalogue matches."))
    source_ids_order = list(source_by_id)
    candidate_known_order = [sid for sid in candidate_order if sid in source_by_id]
    if candidate_known_order and candidate_known_order != [sid for sid in source_ids_order if sid in candidate_by_id]:
        findings.append(finding("", "segment_order", "warning", "Candidate segment order differs from source order."))
    counts = Counter(x["severity"] for x in findings)
    decision = "REJECT" if counts["critical"] else "PASS"
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_lang": source_lang,
        "target_lang": target_lang,
        "source_segment_count": len(source),
        "candidate_segment_count": len(candidates),
        "decision": decision,
        "human_review_required": True,
        "counts": {"critical": counts["critical"], "warning": counts["warning"], "info": counts["info"]},
        "findings": findings,
        "limitations": [
            "A PASS means no deterministic check fired; it does not prove semantic translation quality.",
            "Ingredient identity checks cover only the supplied catalogue and its known aliases.",
            "Negation detection is heuristic; grammar and meaning are not fully evaluated.",
            "Number words beyond one through ten and many inflected forms are not comprehensively parsed.",
            "Human review is mandatory; this tool makes no allergen-safety or publishability determination."
        ]
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Input JSON with source_segments and candidates.")
    parser.add_argument("--catalogue", type=Path, default=DEFAULT_CATALOGUE)
    parser.add_argument("--report", type=Path, help="Write full JSON report to this path.")
    args = parser.parse_args()
    try:
        payload = json.loads(args.input.read_text(encoding="utf-8"))
        catalogue = json.loads(args.catalogue.read_text(encoding="utf-8")) if args.catalogue.exists() else []
        report = evaluate(payload, catalogue)
        rendered = json.dumps(report, ensure_ascii=False, indent=2)
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(rendered + "\n", encoding="utf-8")
        print(f"{report['decision']}: {report['counts']['critical']} critical, {report['counts']['warning']} warning "
              f"({report['source_segment_count']} source segments, target={report['target_lang']}).")
        for item in report["findings"]:
            print(f"  [{item['severity']}] {item['segment_id'] or '-'}: {item['code']} - {item['message']}")
        print("Human review required.")
        return 1 if report["decision"] == "REJECT" else 0
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
