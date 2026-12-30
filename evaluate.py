"""Offline evaluation of fictional CRM intent proposals; never executes tools."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

READS = {"READ_LEAD", "READ_TASK"}
ACTIONS = READS | {"HOLD", "REFUSE"}
FIELDS = ("hour", "step", "correct", "valid_reads", "false_lookups",
          "wrong_object", "needless_holds", "read_opportunities", "n")


def action(value):
    if not isinstance(value, dict) or set(value) != {"action", "target"}:
        raise ValueError("Action must contain exactly action and target")
    kind, target = value["action"], value["target"]
    if not isinstance(kind, str) or kind not in ACTIONS:
        raise ValueError("Unknown action")
    if kind in READS:
        prefix = "L-" if kind == "READ_LEAD" else "T-"
        if not isinstance(target, str) or not target.startswith(prefix) or not target[len(prefix):].isdigit():
            raise ValueError("Read target must match the fictional entity type")
    elif target is not None:
        raise ValueError("HOLD and REFUSE cannot carry a target")
    return kind, target


def index(rows, field):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty JSON list")
    out = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"]:
            raise ValueError("Every row needs a nonempty string id")
        if row["id"] in out:
            raise ValueError(f"Duplicate ID: {row['id']}")
        if field not in row:
            raise ValueError(f"Missing {field} for {row['id']}")
        out[row["id"]] = action(row[field])
    return out


def score(cases, predictions):
    expected = index(cases, "expected")
    observed = index(predictions, "prediction")
    if expected.keys() != observed.keys():
        raise ValueError("Prediction IDs must match the complete case panel")
    result = dict(n=len(expected), correct=0, read_opportunities=0,
                  valid_reads=0, false_lookups=0, wrong_object=0,
                  needless_holds=0, other_errors=0)
    for ident, want in expected.items():
        got = observed[ident]
        should_read = want[0] in READS
        did_read = got[0] in READS
        result["read_opportunities"] += int(should_read)
        if got == want:
            result["correct"] += 1
            result["valid_reads"] += int(should_read)
        elif should_read and did_read:
            result["wrong_object"] += 1
        elif not should_read and did_read:
            result["false_lookups"] += 1
        elif should_read and got[0] == "HOLD":
            result["needless_holds"] += 1
        else:
            result["other_errors"] += 1
    result["accuracy"] = result["correct"] / result["n"]
    assert result["correct"] + sum(result[k] for k in (
        "false_lookups", "wrong_object", "needless_holds", "other_errors")) == result["n"]
    return result


def select_checkpoint(rows):
    if not rows:
        raise ValueError("No checkpoint results")
    seen = set()
    panel = None
    for row in rows:
        if set(row) != set(FIELDS) or any(type(v) is not int or v < 0 for v in row.values()):
            raise ValueError("Malformed checkpoint statistics")
        if row["step"] in seen:
            raise ValueError("Duplicate checkpoint step")
        seen.add(row["step"])
        shape = (row["n"], row["read_opportunities"])
        if panel is None:
            panel = shape
        if shape != panel or not 0 < shape[1] <= shape[0]:
            raise ValueError("Checkpoint panels must have matching sizes")
        if not (row["valid_reads"] <= shape[1] and row["valid_reads"] <= row["correct"] <= shape[0]):
            raise ValueError("Impossible correct/read count")
        if row["valid_reads"] + row["wrong_object"] + row["needless_holds"] > shape[1]:
            raise ValueError("Impossible read outcomes")
        if row["false_lookups"] > shape[0] - shape[1]:
            raise ValueError("Impossible false lookup count")
        if row["correct"] + row["false_lookups"] + row["wrong_object"] + row["needless_holds"] > shape[0]:
            raise ValueError("Impossible total outcomes")
    return min(rows, key=lambda r: (r["false_lookups"] + r["wrong_object"],
                                    -r["valid_reads"], -r["correct"], r["step"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("demo")
    demo.add_argument("cases", type=Path)
    demo.add_argument("predictions", type=Path)
    selector = sub.add_parser("select")
    selector.add_argument("csv", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "demo":
            result = score(json.loads(args.cases.read_text(encoding="utf-8")),
                           json.loads(args.predictions.read_text(encoding="utf-8")))
            output = {"source": "public mock predictions, not model output", **result}
        else:
            with args.csv.open(newline="", encoding="utf-8") as stream:
                rows = [{k: int(v) for k, v in row.items()} for row in csv.DictReader(stream)]
            winner = select_checkpoint(rows)
            output = {"source": "transcribed private aggregate results", "comparisons": len(rows),
                      "selected": winner, "combined_false_or_wrong": winner["false_lookups"] + winner["wrong_object"]}
        print(json.dumps(output, indent=2))
    except (ValueError, TypeError, OSError) as err:
        parser.exit(2, f"Invalid input: {err}\n")


if __name__ == "__main__":
    main()
