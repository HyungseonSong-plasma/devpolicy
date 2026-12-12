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
