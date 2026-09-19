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

## Hardened event core and ledger — 2026-09-18

Same interpreter and command: `python -m pytest`.
Collected 85; PASS 85; FAIL 0; ERROR 0; SKIP 0; exit code 0.
Three baseline tests were updated for explicitly superseded contracts; the
reasons are recorded in implementation decision D3. All other original tests
remain active. New tests cover the audit regressions, exact threshold boundaries,
typed serialization, detached data and partial history-rewriting attacks.

## Immutable Q and pure observation — 2026-09-18

Same interpreter and command: `python -m pytest`.
Collected 138; PASS 138; FAIL 0; ERROR 0; SKIP 0; exit code 0.
New synthetic tests cover Q validation, deep immutability, input aliases,
determinism, configuration identity, analytical metric cases and extreme finite
vector scales. No live state was constructed or observed.

## Invariants, adversarial coverage and CI definition — 2026-09-18

Same interpreter and command: `python -m pytest`.
Collected 159; PASS 159; FAIL 0; ERROR 0; SKIP 0; exit code 0.
The suite contains 600 generated Q cases across six seeded property tests,
in addition to analytical, boundary and regression cases. Generation uses the
standard library; no property-testing framework or formal proof is claimed.
Tests additionally verify concurrent ledger append, full-rewrite limitations,
forbidden side effects, large integer encoding and subnormal truth means.

The CI definition runs this command on push and pull_request with CPython
3.12.14, read-only contents permission and action dependencies pinned by SHA.
A local run is not a GitHub Actions result. No successful remote CI run is
claimed before the implementation commits can be pushed.
