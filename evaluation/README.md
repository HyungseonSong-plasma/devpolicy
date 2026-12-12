# Independent utility evaluation (candidate v1)

This optional repository-only module is not installed with devpolicy and is not an acceptance gate. It does not import or change the policy runtime. Keep the policy source and product read-only during evaluation; only append ledger records on `evaluation/data`. The data branch starts from this candidate; do not rewrite its history or merge records into runtime release branches automatically. Schema changes require reviewed migration; historical records remain immutable.

Each project stores one canonical JSON document per record under `projects/<project>/records/<id>.json`. Evidence, observations, measurements, baselines, evaluations and recommendations are distinct kinds. Stable `key` identifies the event or assessment; use a deterministic ID for repeated collection. Corrections use a new ID and `supersedes` pointing to the current record of the same kind, project and key; never edit an old record. A single baseline snapshot is not a before/after comparison. Source timestamps and retrieval/assessment timestamps differ. Record full SHA and native links; store minimal evidence excerpts and source verification class. Don't infer adoption from policy main, causal utility from tests, or saved time from elapsed commit timestamps. For criterion-level records use actual criterion IDs and a baseline that identifies policy revision; register new policy versions as separate snapshots.

Run from repository root:
```sh
python evaluation/tools/ledger.py validate
python evaluation/tools/ledger.py summary
python -m unittest discover -s evaluation/tests -v
```
The validator implements the subset of JSON Schema used by v1 and checks record references and supersession. Unknown/NOT_EVALUATED measurements have null values. Summary excludes superseded records and does not compute a composite score. SQLite/dashboard are derived consumers, not yet implemented. Local validation is not independent assessment. The evaluation branch is a candidate pending review and CI.
