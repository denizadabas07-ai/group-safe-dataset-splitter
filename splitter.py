"""Create deterministic dataset partitions without separating related samples."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re


SPLITS = ("train", "validation", "test")
FIELDS = ("sample_id", "group", "label", "sha256")
WEIGHTS = (.6, .2, .2)


def load_rows(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("Expected sample_id,group,label,sha256.")
        rows = []
        seen, content_groups = set(), {}
        for row in reader:
            if None in row or any(not row[key] or not row[key].strip() for key in FIELDS):
                raise ValueError(f"Missing field on line {reader.line_num}.")
            row = {key: row[key].strip() for key in FIELDS}
            digest = row["sha256"].lower()
            if row["sample_id"] in seen or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError(f"Invalid digest or duplicate sample on line {reader.line_num}.")
            if content_groups.setdefault(digest, row["group"]) != row["group"]:
                raise ValueError("Identical content appears under different groups. Merge these groups first.")
            row["sha256"] = digest
            seen.add(row["sample_id"])
            rows.append(row)
    return rows


def partition(rows, seed):
    groups = defaultdict(list)
    totals = Counter(row["label"] for row in rows)
    for row in rows:
        groups[row["group"]].append(row)
    if len(groups) < len(SPLITS):
        raise ValueError("At least three distinct groups are required.")
    class_counts = {name: Counter() for name in SPLITS}
    sizes = Counter()
    assigned = {name: [] for name in SPLITS}

    def order(key):
        members = groups[key]
        return (-len(members), min(totals[row["label"]] for row in members),
                hashlib.sha256(f"{seed}:{key}".encode()).hexdigest(), key)

    for index, group in enumerate(sorted(groups, key=order)):
        batch = groups[group]
        counts = Counter(row["label"] for row in batch)
        empty = [name for name in SPLITS if not sizes[name]]
        allowed = empty if len(groups) - index == len(empty) else SPLITS

        def cost(name):
            weight = WEIGHTS[SPLITS.index(name)]
            target = weight * len(rows)
            before, after = sizes[name] - target, sizes[name] + len(batch) - target
            size_delta = (after**2 - before**2) / max(target, 1)
            label_delta = 0.0
            for label, amount in sorted(counts.items()):
                expected = totals[label] * weight
                gap = class_counts[name][label] - expected
                label_delta += ((gap + amount)**2 - gap**2) / max(expected, 1)
            return size_delta + label_delta, SPLITS.index(name)

        chosen = min(allowed, key=cost)
        assigned[chosen].append(group)
        sizes[chosen] += len(batch)
        class_counts[chosen].update(counts)
    result = {}
    for name in SPLITS:
        items = [row for group in assigned[name] for row in groups[group]]
        result[name] = {"groups": sorted(assigned[name]), "sample_ids": sorted(row["sample_id"] for row in items),
                        "count": len(items), "labels": dict(sorted(class_counts[name].items())),
                        "missing_labels": sorted(totals.keys() - class_counts[name].keys())}
    return {"partitions": result, "target_ratios": dict(zip(SPLITS, WEIGHTS)), "seed": seed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--seed", type=int, default=37)
    args = parser.parse_args()
    try:
        print(json.dumps(partition(load_rows(args.manifest), args.seed), indent=2))
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"error: {error}\n")


if __name__ == "__main__":
    main()
