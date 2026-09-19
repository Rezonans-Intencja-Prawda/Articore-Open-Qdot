# O(Q) Phase 1 — baseline and verification

Audit source / initial HEAD: `9532b1ba7c56fe5cd630b7066c433ef679fc1390`.
Implementation branch: `articore-oq-phase1`.

## Unmodified baseline — 2026-09-18

Environment: CPython 3.12.14, Linux, pytest 8.4.2, pluggy 1.6.0.
The original four `core/` files and all original tests were unchanged.
An isolated virtual environment installed the project and its development extra.
Exact test dependency versions are recorded in `requirements-dev.lock`;
the build backend is pinned in `pyproject.toml`.

Command, after activating `.venv`:

```sh
python -m pytest
```

| Suite | Collected | PASS | FAIL | ERROR | SKIP |
|---|---:|---:|---:|---:|---:|
| Evaluation | 11 | 11 | 0 | 0 | 0 |
| Ledger | 7 | 7 | 0 | 0 | 0 |
| Observation | 12 | 12 | 0 | 0 | 0 |
| Total | 30 | 30 | 0 | 0 | 0 |

Exit code: 0. This is a real pytest run, including collection and assertion
rewriting; it does not use the audit's auxiliary in-memory test runner.
The inputs are synthetic; no live Qdot state was created or observed.

The supported interpreter range for this phase is deliberately CPython 3.12.
Other Python versions and Windows are not claimed as verified by this baseline.
