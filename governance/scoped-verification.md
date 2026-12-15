# Scoped verification and archival review (TECT-SVA-001 to 006)

Operational contract, 2026-12-15. This is tooling, not a change to the research
programme, evidence tier or release authority. The reference implementation
before this change is commit `da5c897dc5c747f029311918d9246255d28fae96`.
Read with [enforcement](enforcement-spine.md), [parallel lanes](parallel-lanes.md)
and [continuity](research-continuity.md). Run commands at the checkout root.
Never stage a local diagnostic or publish a path to a private workspace.

## 001: physical consumer scan

`python verification/scripts/check_aggregate_consumers.py` walks top down,
prunes the original exclusions before visiting them and reads each candidate
once. It keeps separate current, historical, migrated and exempt sets for
each frozen volume. The cutover history is still mandatory; use full history.
Do not replace the physical scan by a Git listing: local ignored tooling can
contain additional code. The explicitly ignored repository-root pytest
scratch directory is outside this scan only after checking Git and the
declared evidence selectors. Nested names are not a blanket exception.
Unreadable applicable paths, bad decoding and partial Git streams are errors.
Do not solve an access error by changing permissions or declaring a new exception.

## 002: publication and commit boundaries

Public candidate paths are not the physical sources, recovery inputs, PDF
notes or the staging area. In a checkout, Git failure, collisions, unmerged
entries, tracked ignore violations and links are blocking. A diagnostic
copy without Git cannot clear release. Public hygiene, text, P0, claim
language and path checks use one candidate inventory, with their own selectors.
The physical P2 and bundle checks remain separate. Catalog computation reads
current bytes; old size/mtime cache entries no longer supply evidence.

Run the existing watcher in the registered lane. Use a JSON request with
`message` and an exact `paths` array (both names for a rename). The historical
`["-A"]` whole-batch convention remains; do not mix it with scoped requests.
The watcher compares prospective paths after the PDF build and again after
staging. It checks actual staged JSON by object ID in one batch and refuses
staged/worktree divergence. Only the existing frozen checkout EOL rule is
exceptional. The session lock, source fingerprint, HEAD, branch, queue,
index tree, raw bytes and resulting parent/tree are separate controls.
Never rely on a timestamp to accept a changed current source with the same
PDF. The staged delta guard also covers the common preamble and builder.
This does not certify arbitrary TeX transitive dependencies, rendering or a
compiler environment: inspect them and rebuild/review separately when changed.
The general advisory PDF check and mandatory integration check remain distinct.

## 003: bounded reuse

`gates.py` remains the gate list. The strict pair shares only successful
per-file AST facts for the declared code-discipline invocation. Both roles
enumerate and reread the physical inputs and issue their own verdicts. A
changed context or input invalidates the pair. There is no saved PASS.
Doctor and release can still run independently. Proof-map generation indexes
note stems once and constructs and checks one complete shard set. Catalog
and map writers skip identical bytes. Management and map remain independent:
their mutable references, discovery, history and existence checks do not have
one proven immutable input contract. No general cross-run or cross-gate cache,
parallel write, abbreviated authority scan or weakening of mandatory checks.

## 004 and 005: optional read-only views

```text
python verification/scripts/evidence_lifecycle.py task:T-054 result:R-604
python verification/scripts/evidence_lifecycle.py --search finite-samples
python verification/scripts/evidence_lifecycle.py --portable
python verification/scripts/evidence_lifecycle.py --portable --compare <prior-digest>
python verification/scripts/shared_ownership.py --repo A <root-a> --repo B <root-b> --path README.md
```

Use these on release-checked inputs. The first view follows structured links,
reports cycles, negative and indirect references, and distinguishes activity
from a task's last route decision. Unknown, disputed, shared or unreferenced
does not mean unused. The second compares only the existing portable sample;
commit, recipe, assumption, graph, bytes or consumer drift requires review.
Restore missing evidence only from verified originals in an approved checkout.
Conflicts are preserved, never overwritten. A comparison is not a backup,
archive transition, authorization, test exemption or evidence of a theorem.

The optional overlap query accepts local Git roots one at a time by alias and
applies each relative target to each root. Keep output local. TECT, TECT-YM,
TECT-Evidence and its publication checkout have distinct authorities even if
they consult the same files. Gitlinks are opaque. Distinguish same path,
same bytes, same physical identity and possible text references. Missing,
ignored, changed, aliased or referenced inputs require review by the owner.
Unstaged text elsewhere, dynamic references and unnamed folders are not ruled
out. Even OBSERVED_ONLY never grants cleanup. No automatic scheduling,
permanent classification, deletion, relocation, Git staging across projects,
or coupling to another project's availability.

## 006: independent replay and recovery

- Run `python -m pytest -p no:cacheprovider verification/tests`, then
  `python verification/scripts/build_catalog.py --check`, standalone doctor,
  release and strict PDF gates. Regenerate only from original authorities,
  with the catalog last. The ordinary full rebuild remains `regen_all.py`.
- After promotion, non-force push and remote readback, run
  `python verification/scripts/check_research_continuity.py --strict-baseline`.
  Add `--no-share` to run separate doctor/release processes. Both endpoints
  must be clean, pinned and equal, including remote, queue and counts. This
  detects endpoint drift, not an intervening edit restored before the next
  observation. Keep single-writer isolation. No remote read means no strict PASS.
- A failed watcher leaves requests pending. Empty diff alone is not a receipt.
  A hidden in-flight marker blocks restart. Preserve it and the queue, inspect
  Git HEAD, reflog, parent, branch and tree. Run
  `python verification/scripts/staged_guard.py committed --expected <pin>`
  using the exact marker text. Only on success may the integration owner
  reconcile that exact batch into the private done area. For a failed or
  ambiguous commit, keep the evidence, recheck the approved diff and require
  explicit reconciliation before a new attempt. Never automatically recommit.
- Use the registered lane and its fixed request. `prepare` and `promote`
  accept the same optional `--managed-validation` for a detached local
  managed worktree. Promotion still requires the original base, clean trees,
  complete release and strict note checks. After a transport interruption,
  read the remote ref and existing run for the fixed commit first. A moved
  base requires review, never force. A successful local commit, push, CI,
  Pages deployment and live readback are different facts.
- For regressions stop reuse, rerun independent CLIs on the same pinned
  inputs, and compare against the reference in isolation. Roll back tooling
  only by a reviewed forward change and regenerate readers. Never restore
  old ledgers over new records or edit historical references for speed.
