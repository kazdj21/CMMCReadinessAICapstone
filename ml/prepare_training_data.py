"""Build a leakage-screened, government-derived family-label training table.

Run from the project root: python -m ml.prepare_training_data
The output is training material, not real contractor evidence.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "regulatory"
OUTPUT = ROOT / "data" / "ml"

# Strip bracketed objective tags and canonical IDs so the label cannot be read
# directly from a source reference embedded in the training text.
OBJECTIVE_TAG = re.compile(r"\b[A-Z]{2}\.L2-\d+\.\d+\.\d+\[[a-z]\]", re.I)
REQUIREMENT_TAG = re.compile(r"\b[A-Z]{2}\.L2-\d+\.\d+\.\d+\b", re.I)


def clean(text: str) -> str:
    """Normalize whitespace and remove explicit regulatory IDs from text."""
    text = OBJECTIVE_TAG.sub(" ", text)
    text = REQUIREMENT_TAG.sub(" ", text)
    return " ".join(text.split())


def read_csv(name: str) -> list[dict[str, str]]:
    with (SOURCE / f"{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def token_set(text: str) -> set[str]:
    """Use normalized word tokens for reproducible exact/near duplicate checks."""
    return set(re.findall(r"[a-z0-9]+", text.casefold()))


def main() -> None:
    examples = read_csv("implementation_examples")
    objects = read_csv("assessment_objects")

    # Group repeated Examine phrases first so each phrase has one family label
    # only when every observed parent requirement belongs to that same family.
    grouped: dict[str, dict[str, set[str] | str]] = {}
    for row in objects:
        if row["method"] != "Examine":
            continue
        text = clean(row["object_text"])
        key = " ".join(re.findall(r"[a-z0-9]+", text.casefold()))
        if not key:
            continue
        if key not in grouped:
            grouped[key] = {"text": text, "families": set(), "parents": set()}
        grouped[key]["families"].add(row["domain"])
        grouped[key]["parents"].add(row["requirement_id"])

    rows: list[dict[str, str]] = []
    for row in examples:
        text = clean(row["ml_text"])
        if text:
            rows.append({"text": text, "label": row["domain"], "kind": "example",
                         "parent_requirement_ids": row["requirement_id"],
                         "source_id": row["source_id"]})
    ambiguous = 0
    for item in grouped.values():
        families = item["families"]
        if len(families) != 1:
            ambiguous += 1
            continue
        rows.append({"text": item["text"], "label": next(iter(families)), "kind": "examine",
                     "parent_requirement_ids": "|".join(sorted(item["parents"])),
                     "source_id": "DOD_L2_2024_2_13"})

    # Remove exact normalized text duplicates while retaining first provenance.
    seen: set[str] = set()
    unique = []
    for row in rows:
        key = " ".join(re.findall(r"[a-z0-9]+", row["text"].casefold()))
        if key not in seen:
            seen.add(key)
            unique.append(row)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    target = OUTPUT / "candidate_training.csv"
    with target.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(unique[0]))
        writer.writeheader()
        writer.writerows(unique)
    # Store a small reproducibility record alongside the training table.
    metadata = {"rows": len(unique), "family_labels": sorted({r["label"] for r in unique}),
                "ambiguous_examine_phrases_excluded": ambiguous,
                "source_csv_sha256": {name: hashlib.sha256((SOURCE / f"{name}.csv").read_bytes()).hexdigest()
                                      for name in ("implementation_examples", "assessment_objects")},
                "candidate_sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
                "warning": "Government-authored guidance examples and assessment objects; not contractor assessment evidence."}
    (OUTPUT / "preparation_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
