# knowledgegraph
data management from paper or research materials

## Purpose
Central collection of development governance, quality policy, and verification tooling, initially imported from Trends. This is an import checkpoint, not yet a standalone tool release or a replacement of the Trends policies.

| Location | Content |
| --- | --- |
| `code_quality/` | Original inspector, controller, gate, tests, specifications, and historical records |
| `knowledgeGraph/quality/` | Original quality policies, design and review evidence |
| `knowledgeGraph/development/main_integration_policy_v1.json` | Existing Trends integration policy, retained as reference |
| `archive/trends/` | Project-specific roadmap snapshot, archived CI templates and historical requirements (not active) |
| `import_manifest.json` | Exact source commit, imported file/blob identities, and referenced historical material |

Source: [Trends at 2f7dbd0](https://github.com/HyungseonSong-plasma/Trends/tree/2f7dbd08f1d7f7218c85df40649f974b86eb40f6). Original records remain in Trends. No product source, PDFs or databases are migrated. Project-specific code and fixtures require adaptation before execution here; the archived requirements include a known vulnerable PDF dependency and must not be installed for untrusted documents. No standalone tests or approval are claimed by this import.

## Next step
Consolidate the existing material into a minimal common constitution and protocol; separate product-specific verification adapters and state. Preserve historical evidence and establish a standalone verification baseline before changing Trends to consume devpolicy. Proposed governance simplification is not yet adopted.

## Candidate standalone package

The [policy separation](policy/README.md) defines additive common and Trends-specific policies. The `devpolicy/` package contains the candidate resolver, generic inspectors, gate evaluation and Trends planning adapter. Run `python -B -m unittest discover -s tests_devpolicy -v` and `python -B -m devpolicy --profile trends --revision R1 --scope candidate`. This does not adopt the policy in Trends or establish scientific acceptance. Imported `code_quality/` and `knowledgeGraph/` are frozen historical reference.
