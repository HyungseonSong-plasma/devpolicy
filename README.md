# DevPolicy

Candidate detachable development governance tool. No product runtime dependency; no production acceptance claim. Python >=3.11, no runtime dependencies.

Install from a reviewed Git commit (not an unverified PyPI package):
```sh
pipx install 'git+https://github.com/HyungseonSong-plasma/devpolicy.git@<commit>'
devpolicy init --target /path/to/Trends --profile trends --commit <commit> --product-tests 193
devpolicy status --target /path/to/Trends
devpolicy verify --target /path/to/Trends --python /path/to/product-env/bin/python --revision R1 --output /tmp/new-evidence --trusted
devpolicy detach --target /path/to/Trends
pipx uninstall devpolicy
```

Install/update the tool itself using pipx; `devpolicy update` repins the two managed project files to the currently installed package and explicit source commit. Roll back by reinstalling the previous reviewed version and repinning. No implicit remote update or auto commit. Detach refuses partial, modified or symlinked integration files and preserves all other files. Do not run lifecycle operations concurrently. CI uses a pinned reusable workflow; local package hash checks detect mismatches but cannot authenticate a caller-supplied source commit without external provenance. Git history records attach/detach changes. Evidence must live outside target and tool directories.

Active policy: `devpolicy/data/`; original `code_quality/`, `knowledgeGraph/`, `archive/` retained as historical evidence. See [policy migration](policy/README.md). Trends candidate verification currently covers static architecture and product tests only; Reader/corpus and scientific acceptance remain separate. Independent review and adoption remain NOT_EVALUATED.

## REV-04 frozen reproduction
Reusable CI runs separate product, Reader synthetic and corpus evidence scopes. Reader uses the historical pinned dependencies only on generated fixtures in an isolated job without downloaded PDFs. The corpus interpreter rejects legacy pypdf. Seven frozen PDF identities, source/object baselines and aggregate hashes remain pinned; Reader case identities are frozen at 23. No fresh holdout or independent scientific acceptance. Use `devpolicy regress --help` for explicit local runs. Legacy meta verification remains historical and not replaced by these runs.

## REV-05 active inventory and historical evidence
Only the installed `devpolicy/` package is active. `code_quality/`, `knowledgeGraph/` and `archive/` are read-only historical references, not a second maintained implementation. `devpolicy inventory` checks the active module map; `devpolicy meta --output report.json` and `devpolicy meta --mutations --output new-dir` replay the 31 historical synthetic cases and seven preselected mutants against installed code. Historical paths and files are retained to preserve provenance. Full independent acceptance is not approved.

## Maintenance baseline (REV-06 candidate)

The five historical read-only lifecycle modes are available under `devpolicy report`: snapshot, delta, history, independence and roadmap. Use `--output` outside inputs and workspace; reports never overwrite. Exit 1 denotes review-required findings, 2 invalid input. No automatic acceptance or RI closure.

The rollback CI checks previous v0.4/v0.5 and the current candidate against v0.5 on the same pinned Trends product. Product, connection and prior evidence equivalence are required. On future version changes, update the reviewed prior baseline pins; no automatic adoption.

Policy tooling is intended to enter maintenance after this stabilization. New features require an observed product-development need, scoped acceptance and rollback evidence; no routine policy expansion. The two managed files in Trends are the sole new integration surface. Existing historical files remain unchanged. Independent review, G5 approval and formal Trends adoption remain blocked/not evaluated; no automated branch-protection changes or release approval. The protocol is a policy specification, not a fully automated process engine.
