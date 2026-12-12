"""Read-only validator for the optional evaluation ledger; stdlib only."""
import argparse
import json
import math
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def read(path):
    def pairs(items):
        out = {}
        for k, v in items:
            if k in out:
                raise ValueError(f"duplicate JSON key: {k}")
            out[k] = v
        return out
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)))

def check(v, s, path="$"):
    def fail(msg):
        raise ValueError(f"{path}: {msg}")
    if "oneOf" in s:
        matches = 0
        for sub in s["oneOf"]:
            try:
                check(v, sub, path)
                matches += 1
            except ValueError:
                pass
        if matches != 1:
            fail("expected exactly one schema variant")
    if "const" in s and v != s["const"]:
        fail("constant mismatch")
    if "enum" in s and v not in s["enum"]:
        fail("invalid enum")
    types = {"object": lambda x: isinstance(x, dict),
             "array": lambda x: isinstance(x, list),
             "string": lambda x: isinstance(x, str),
             "null": lambda x: x is None,
             "number": lambda x: type(x) in (int, float) and math.isfinite(x)}
    if "type" in s:
        names = s["type"] if isinstance(s["type"], list) else [s["type"]]
        if not any(types[t](v) for t in names):
            fail("invalid type")
    if isinstance(v, str):
        if len(v) < s.get("minLength", 0) or ("pattern" in s and not re.search(s["pattern"], v)):
            fail("invalid string")
    if isinstance(v, list):
        if s.get("uniqueItems") and len({json.dumps(x, sort_keys=True) for x in v}) != len(v):
            fail("duplicate items")
        if "items" in s:
            for i, x in enumerate(v):
                check(x, s["items"], f"{path}[{i}]")
    if isinstance(v, dict):
        props = s.get("properties", {})
        if set(s.get("required", [])) - v.keys():
            fail("missing required keys")
        if s.get("additionalProperties") is False and v.keys() - props.keys():
            fail("unexpected keys")
        for k in v.keys() & props.keys():
            check(v[k], props[k], f"{path}.{k}")

def validate(root=ROOT):
    schema = read(root / "schemas/record-v1.schema.json")
    rows = {}
    for p in sorted((root / "projects").glob("*/records/*.json")):
        r = read(p)
        check(r, schema)
        if p.stem != r["id"] or p.parent.parent.name != r["project"] or r["id"] in rows:
            raise ValueError(f"path or duplicate ID: {p}")
        datetime.fromisoformat(r["observed_at"])
        rows[r["id"]] = r
    if not rows:
        raise ValueError("empty ledger")
    replaced = set()
    def ref(r, key, kind):
        if key not in rows or rows[key]["kind"] != kind or rows[key]["project"] != r["project"]:
            raise ValueError(f"{r['id']}: invalid {kind} reference {key}")
    for r in rows.values():
        d, kind = r["data"], r["kind"]
        for key in r["evidence_ids"]:
            ref(r, key, "evidence")
        old = r["supersedes"]
        if old is not None:
            ref(r, old, kind)
            if old in replaced or rows[old]["key"] != r["key"] or datetime.fromisoformat(rows[old]["observed_at"]) >= datetime.fromisoformat(r["observed_at"]):
                raise ValueError(f"invalid supersession: {r['id']}")
            replaced.add(old)
        if kind in ("baseline", "observation", "evaluation", "recommendation") and not r["evidence_ids"]:
            raise ValueError(f"missing evidence: {r['id']}")
        if kind in ("evaluation", "measurement") and d["baseline_id"] is not None:
            ref(r, d["baseline_id"], "baseline")
        if kind == "measurement":
            measured = d["status"] == "MEASURED"
            if measured != (d["value"] is not None):
                raise ValueError("measurement status/value mismatch")
            if measured and (not r["evidence_ids"] or not d["period_start"] or not d["period_end"]):
                raise ValueError("measured value needs evidence and period")
            if d["denominator"] is not None and d["denominator"] <= 0:
                raise ValueError("invalid denominator")
        if kind == "evaluation":
            for key in d["measurement_ids"]:
                ref(r, key, "measurement")
        if kind == "recommendation":
            ref(r, d["evaluation_id"], "evaluation")
    live = [r for i, r in rows.items() if i not in replaced]
    keys = [(r["project"], r["kind"], r["key"]) for r in live]
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate active event key")
    return rows, live

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["validate", "summary"])
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    rows, live = validate(args.root)
    if args.command == "validate":
        print(f"PASS: {len(rows)} records; {len(live)} active")
    else:
        from collections import Counter
        print(json.dumps({"records": dict(Counter(r["kind"] for r in live)), "evaluations": [r for r in live if r["kind"] == "evaluation"]}, indent=2))

if __name__ == "__main__":
    main()
