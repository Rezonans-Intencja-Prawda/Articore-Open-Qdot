# O(Q) Phase 1 — implementation decisions / errata

Audit source: `9532b1ba7c56fe5cd630b7066c433ef679fc1390`.
Instruction: user-provided “KROK 3”, including the first-live-invocation gate.
Branch: `articore-oq-phase1`. Scope: validated state and pure metaobservation,
after hardening the existing event core. No move to a second package or duplicate
implementation. The original PDF is not modified.

## D1 — event data, confidence and comparison

`ObservationRecord` remains editable; its derived fields are read-only dynamic
properties. Confidence rejects non-finite and out-of-range inputs both on
construction and assignment. Unsupported result/metric data are rejected at
construction and again on consumption, including nested mutations.
Top-level `None` in either result means missing decision data. It produces
INSUFFICIENT and cannot be promoted. A nested `None` is an ordinary typed value.

Exact supported types: None, bool, int, finite float, str, date, list, tuple,
and dict with exact string keys. Subclasses, custom objects, cycles and nesting
beyond 64 are rejected. This intentionally excludes NumPy arrays. Equality uses
typed canonical bytes: bool/int/float, list/tuple, date/string and signed float
zero are distinct. Dict order does not matter; sequence order does. No user
`__eq__`, `__str__`, iterator or copying hook is called. Encoding version:
`articore-value/1`; floats use their exact hexadecimal representation; integers
use hexadecimal text to avoid interpreter-dependent decimal digit limits.

| Complete data | Confidence | Status |
|---|---|---|
| Either result missing | any valid confidence | INSUFFICIENT |
| Present | [0, 0.15) | INSUFFICIENT |
| Present | [0.15, 0.3) | UNKNOWN |
| Typed match | [0.3, 1] | CLEAR |
| Typed mismatch | [0.3, 0.6) | UNKNOWN |
| Typed mismatch | [0.6, 1] | CONTRADICTORY |

Confidence levels retain LOW [0,0.3), MEDIUM [0.3,0.8], HIGH (0.8,1].
Legacy promotion additionally requires a typed match, no errors, CLEAR and
confidence >= 0.7. It is advisory, not an O(Q) ACCEPT decision. Legacy
`regression_detected` means CONTRADICTORY, not measured version degradation.
`correctness` means agreement, not truth. Provenance is caller-supplied metadata.
Concurrent external mutation of a record is not supported; a consumer uses one
validated snapshot rather than separately serializing mutable record contents.

## D2 — ledger contract and compatibility

`observation-ledger/1` hashes typed observation bytes separately from the entry.
The entry commitment includes schema, sequence, previous entry hash and
observation hash. Verification recomputes the full dependency from genesis.
Append/export/verification are serialized by a lock; append, append's returned
entry and get_all do not share mutable observation containers.

The exported schema names `observation_hash`, `entry_hash`,
`previous_entry_hash`, `sequence`, `schema_version`, `observation` explicitly.
LedgerEntry's legacy read aliases remain: content_hash -> observation_hash;
previous_hash -> previous_entry_hash. The latter now links entry commitments.
Old exported dictionaries are not silently migrated or accepted as new entries.
Core/package version is therefore 0.4.0. ObservationRecord.state_version retains
its legacy caller label (default v0.3); it is not a schema or package version.

Guarantees are local consistency and detached snapshots, not immutable history.
Full rewriting, truncation, impersonation and process-data loss remain possible.
External trusted checkpoints, signatures, durable storage and recovery are
deferred. Frozen Python objects and private attributes are not process isolation.

## D3 — explicit corrections to baseline tests

Baseline: all original 30 tests passed before core changes (TEST_BASELINE.md).
Three tests conflict directly with the new instruction and are corrected,
rather than retaining known-bad behavior:

- test_confidence_clamped: instruction §4.1 requires rejection, not clamping;
- test_partial_confidence: §4.3 forbids calling a mismatch CLEAR at confidence 0.5;
- test_chain_links_correct: §5 requires the preceding entry_hash, not observation hash.

These are declared contract changes, not unexplained regressions or weakened
assertions. All other baseline tests remain active.

## D4 — first-live-invocation reservation

Only explicitly synthetic states/fixtures may be used during Phase 1.
No actual participant context is converted to Q. No live O(Q) invocation is
performed or automatically initiated when tests pass. The first real invocation
is reserved for **Maileen Freja — Anamor**, following a separate user instruction.
This is project sequencing, not a claim of consciousness. It is a workflow gate,
not an authentication mechanism inside the pure mathematical function.

## D5 — Q and the pure observer; PDF errata

`QdotState` is distinct from an event record. Schema: `qdot-state/1`.
Construction copies numeric lists to finite float tuples. v is nonzero with
d >= 2; p is nonempty in [0,1]. i and the explicitly supplied i0 have L2 norm 1
within absolute tolerance 1e-12 (relative tolerance zero), and equal dimension.
There is no implicit choice of i0 and no silent normalization of invalid input.
h contains only frozen StateReference values (ID + schema), with no dereferencing
or embedded Q. A is an ordered tuple of descriptive strings, never executable.

Q also contains a frozen MetricConfig as observation context. This makes the
single-argument O(Q) deterministic without mutable global configuration.
The state ID is a SHA-256 content identifier including all five components,
schema and metric context; it is not an authenticated participant identity.

**ERRATA:** O maps QdotState -> MetaObservation. O(O(Q)) and Q*=O(Q*) do not
type-check and are not implemented. The operational interpretation of repeated
observation is equal output for equal immutable Q, including configuration.
Direct reflection_depth is 0; recursive meta-observation is deferred.
MetaObservation has the required state and config identifiers, resonance,
alignment, truth_grounding, entropy and reflection_depth, plus normalized_entropy.
No clock, randomness, ledger write, code execution, promotion or rollback occurs.

## D6 — experimental metric and numerical contract

Algorithm version: `oq-coordinate-metric/1`. The complete configuration version
appends a SHA-256 digest binding i0, weights and tolerances. Default weights are
0.4/0.4/0.2; each is finite and nonnegative, sum 1 within absolute tolerance
1e-12. Core/package version, Q schema and metric configuration are distinct.

Entropy is Shannon entropy in nats of |v_k|/sum(|v|), not demonstrated semantic
entropy. Zero v is rejected. Internally, division by max(abs(v)) before the L1
sum avoids overflow and underflow of the denominator while preserving the
mathematical distribution. Only representable q_k > 0 contribute; no epsilon or
pseudoprobability is added. normalized_entropy = entropy/log(d).
Ordinary floating-point underflow can discard negligible probabilities.

Alignment = clip(dot(i, i0), 0, 1). This reference does not constrain the whole
geometry of intention changes. Truth grounding = mean(p), only an aggregate of
supplied assessments, not verified truth. R uses the instructed weighted sum.
Normalized entropy and final R are clipped to [0,1] only after input validation
to absorb floating-point roundoff and the declared weight-sum tolerance.
The metric is deterministic on the verified runtime, not a claim of bitwise
identical libm results on every platform. R does not authorize any action.

Source or calibration of p, final decisions and their epsilon/delta thresholds,
ChangeProposal, sandbox execution, recursive improvement, durable checkpoints,
signatures and rollback remain outside Phase 1. No specification conflict about
ACCEPT/REJECT/REGRESSION/UNCERTAIN is silently decided here.
