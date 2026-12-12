# DevPolicy policy separation — REV-01A

**Candidate only.** The imported sources at commit `b216fd4229ba69d0e3f3b6dd85bce5d4416fe396` remain unchanged. No existing Trends approval, default adoption, or G5 blocker is altered.

- `../devpolicy/data/common/protocol.json`: common constitution, lifecycle, integration, closure and evidence reporting.
- `../devpolicy/data/common/quality.json`: general criteria and stable legacy QA IDs; no project execution bindings.
- `../devpolicy/data/profiles/trends/profile.json`: additional scientific criteria, execution bindings, project settings, and last imported checkpoint. `legacy_acceptance` preserves the original wording for migration reconciliation; the resolver adds this wording as an additional project requirement, never replacing the common criterion.
- `migration/inspector_map.json`: preliminary inspector boundary map; actual extraction requires import and execution verification.
- `migration/verification.json`: criterion roundtrip check; not product acceptance.

Policy resolution: common mandatory requirements plus applicable product criteria; a profile cannot replace common acceptance requirements, change required status, or silently waive a gate. Common quality thresholds marked UNDEFINED stay unresolved until approved. The existing Trends policy stays authoritative until separately reviewed adoption. Project state is a historical snapshot, not current status. Original inspectors remain at historical paths; the candidate standalone package and CI are documented in [runtime.md](migration/runtime.md). Do not execute legacy workflows as standalone checks.

Next: isolate generic inspector imports, parameterize controller and gate paths, introduce a deterministic resolver with negative tests, establish independent verification and merge review, and then integrate Trends via pinned policy version. No new manual report per gate is intended.

REV-03: active policy data is packaged once under `devpolicy/data/`; original imported evidence is unchanged. The packaged inventory is an explicit snapshot of historical binding metadata, not an assertion all inspectors have been migrated.
