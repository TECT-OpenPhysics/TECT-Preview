# Parallel lanes and the integration controller

Binding operational policy, 2026-09-07. This implements AGENTS.md; it grants
no scientific promotion. Applies to current and future proof, paper, review,
and tooling lanes. `verification/scripts/lane_control.py` is the controller.

## Isolation and ownership

The canonical TECT checkout is the integration workspace. Each writing task
registers its task ID, repository, role and workspace before writing. Same-repo
writers use separate Git worktrees and `codex/lane-<id>` branches. Independently
governed repositories (including TECT-YM) retain their own checkout, checks,
commit history and push target. A thread's displayed project is not permission
to write that project's canonical checkout when its registered workspace differs.
The controller refuses duplicate writer workspaces and nested workspaces across
different repositories. Read-only consumers pin source commit and file hashes.

Run the controller from the canonical checkout with `--root <canonical-path>`
from other workspaces. Its runtime registry, immutable checkpoint requests,
status, blockers and locks live in gitignored `internal/lane-control/`.
These are operational records, never scientific evidence. Loss of runtime state
requires re-registration and reconciliation with Git and actual task states;
never infer that a lost receipt means a checkpoint was integrated.

New lanes use exactly the same registration/provision/authorization/submit procedure. The
recurring controller discovers new tasks in this project, verifies their actual
purpose and repository, and registers writers; ambiguous or read-only tasks are
not silently turned into proof workers. Registering a lane does not create a
new research objective, launch a new task or spend an unapproved proof budget.

## Continuous work and immutable checkpoints

1. Work and run source-local tests in the lane workspace. All original evidence,
   exact-byte, append-only, PDF and claim-scope rules still apply there.
2. At a logical checkpoint use the existing release-gated commit procedure.
   Lane branches make local checkpoint commits; only the integrator pushes the
   configured canonical branch. Independent repositories keep their own policy.
3. Submit a fixed base and commit with `submit`. Working edits may continue after
   submission: integration always reads that fixed commit, never a moving HEAD
   or another worker's index. At most one pending checkpoint per lane provides
   backpressure without stopping that lane's research.
4. `prepare` creates a detached validation worktree from the submitted commit
   when its base equals the current canonical HEAD. Checks and PDF work happen
   there, without requiring quiet in every source worktree. An obsolete base
   requests a bounded rebase/replay review for that submission only. Replay
   append-only records with fresh IDs using their authoritative append tools;
   do not merge generated catalogs, renumber published records or overwrite
   source hashes. Regenerate derived surfaces after the authoritative replay.
5. The integration owner verifies the release gate, PDF/render disposition,
   scope, exact submitted HEAD, and clean canonical index, then fast-forwards
   the canonical branch to that HEAD. A canonical change during checks requires
   revalidation against the new base. Push only its configured branch target,
   without force, and verify remote HEAD. Record a receipt only after actual
   promotion, and record push failure separately; local success is not backup.

Never stage another worktree's files. No worktree deletion, pruning, branch
deletion, force pushes, automatic stash/reset, or abandoned lock stealing.
Old snapshots remain recoverable and are reviewed for retention at checkpoints.
Disk pressure pauses new provisioning, not deletion of research.

## One recurring controller, arbitrary lanes

One Codex heartbeat on the coordinating task runs every 30 minutes. Each pass
reads this policy and `tick`, then checks live task status before dispatching.
It handles one integration at a time, oldest eligible request first, skipping
requests that need review. Different repositories need no global release lock.
The commit watcher has an OS-held per-worktree lock; it fails rather than
staging/committing after a source snapshot changed during validation.

Use `dispatching` before sending a task message and `sent` after delivery;
an ambiguous delivery stays `dispatching` until read-back reconciliation. This
prevents a network retry from starting the same task twice. Do not repeatedly
message busy workers or wake completed goals. A controller turn that finds no
actionable change performs no proof runs, PDF builds, catalog generation or
commit. Report meaningful changes, failures and needed decisions only.

Blockers register exact input paths and hashes plus a UTC review time. An input
change or the deadline produces REVIEW_REQUIRED, not scientific success or an
automatic stop. The owner states the next evidence target, continuation limits,
revisit condition and budget before bounded continuation. Repeated unchanged
failure must cause this review, not infinite automatic retries. Existing
direction-control records and explicit research holds remain authoritative.

The heartbeat is a scheduler for safe coordination, not a 24/7 uptime guarantee:
it depends on the host, app, permissions and usage availability. A source lane
can compute continuously; only its brief checkpoint commit must serialize its
own writes. Mathematical conflicts need a scoped owner review. Isolation avoids
shared-index races; it cannot automatically resolve contradictory mathematics.

### Mainline-managed integration (operator clarification, 2026-09-15)

The active mainline managing task owns completion of an authorized checkpoint's
integration and non-force push; it must not rely on a separate task eventually
waking up. It may act as the integration controller after confirming the prior
controller is inactive, announcing the handoff and recording the current owner
in runtime state. Proof editing stays in its registered isolated lane. Central
writes still use fixed-commit prepare/promote, the existing OS-held locks,
release/fresh-PDF checks, clean-base rechecks and verified remote HEAD. An active
controller, unresolved conflict or failed check is a real blocker; an idle
paper task or an untriggered heartbeat alone is not. This clarification grants
no force push, hidden source-hash replacement or scientific promotion.

## Submission contracts (2026-12-15)

A workspace is not a grant to merge. All new internal checkpoints, including
new lanes and replacements, require a private integration-owner authorization.
Use the controller from the trusted canonical checkout, not one selected by
the submitting writer. As with the existing lane registry, this is a local
cooperative control: P0 is trusted. Digests bind records and detect drift;
they are not signatures, OS access controls, or a sandbox for untrusted code.
Do not run unreviewed third-party code as an integration owner.

### Before a checkpoint

1. Prefer bounded work in an existing lane when ownership and scope coincide.
   Read-only investigations do not create writers. For a new writer use
   `register` and `provision`, or provide an already isolated workspace on
   `codex/lane-<id>`. Only previously reconciled adopted branches are exceptions.
   Do not use another checkout's branch, index or active workspace for replay.
2. Agree on one task, testable question, stop/review condition and literal path
   list before changing the approved scope. Include generated outputs that
   really change. Preserve all claim, evidence-role, direction, portability,
   ledger and publication rules. Store the contract locally, outside published
   files. Example schema (replace placeholders, including the base SHA):

```json
{
  "task": "bounded review", "question": "Does the stated input meet the gate?",
  "stop": "Hold on inconsistent inputs or exhaustion of the review budget",
  "base": "<full current main commit>", "branch": "codex/lane-example",
  "kind": "research", "paths": ["reviews/example.md"], "inputs": []
}
```

3. Each declared dependency is an object with `repo` (approved absolute local
   checkout), `commit` (full HEAD), `path` (literal relative file), `sha256`
   (raw working bytes) and `role` (e.g. reference_only). The file must match
   the committed and indexed blob and mode. Do not grant publication or
   scientific authority from role text. Use only trusted local checkouts.
   An empty list declares no such dependencies; undeclared or dynamically
   discovered inputs require owner review, not an inference of completeness.
   Shared folders never imply write permission in another research project.
4. The controller runs `authorize --lane <id> --scope <local-json>`. The
   printed contract digest pins the lane, registered writer and scope. A
   revised scope needs a new authorization. A pending checkpoint cannot be
   silently replaced. Use the existing watcher with an exact queue path list.
5. `submit --lane <id> --contract <digest> --head <sha>` checks reachability
   from the registered branch. Earlier commits remain admissible while work
   continues on that branch. Base-to-head history must be linear, with no
   unlisted intermediate paths; the final changed set must match exactly.
   Both ends of renames are required. A Gitlink or symlink cannot enter a
   proposed tree. This establishes membership, not individual authorship.

### Review, promotion and recovery

- `check-submission --request <id>` checks eligibility without building a
  worktree, running a candidate gate, or changing a research record. A
  missing legacy contract is CONTRACT_REVIEW_REQUIRED. Never infer a grant
  from old diffs or promote a historical request by adding metadata to it.
- Verifier, policy and automation changes (see `lane_contract.protected`)
  require a separate `tooling` scope. After independent review and hostile
  fixtures, record `review-tools --request <id> --head <sha> --tree <tree>
  --evidence <review-locator>`. The locator is a human disposition, not
  machine proof of review. Review before executing a new validator. The
  controller replays the base revision's outer release policy and PDF reader
  on the candidate, then the candidate's own release and strict PDF checks.
  Nested gate scripts are candidate code: compare changed implementations
  independently. A policy incompatibility requires a separately reviewed
  transition. Never relax a gate just to make both versions pass.
- Preparation and final promotion recheck eligibility. Only one integrator
  holds the release lock. Submissions serialize on the controller lock and
  can continue during validation. On busy locks, read the existing request
  before retrying; never steal a lock. Do not poll old receipt bodies or
  materialize a detached checkout for a blocked request.
- On a new base or a legacy request, review and replay on the owning branch
  or an explicitly named registered replay writer. Run `authorize` with the
  new scope and `--replaces <old-id> [--writer <writer-lane>]`, then use
  `resubmit` with the new digest. Preserve the original record. A superseded
  receipt is not a successful integration. Do not reuse a prior tool review.
- An interruption after fast-forward can be reconciled by `receipt` only
  when the validated request digest, current clean main HEAD and tree still
  agree. Otherwise stop that request for manual reconciliation. A successful
  integration receipt does not certify a remote push or deployment.
- Regression suite: `python -B -m pytest -p no:cacheprovider -q
  verification/tests/test_lane_control.py verification/tests/test_lane_contract.py`.
  Use isolated synthetic fixtures; do not mutate active checkouts for a test.

## TECT-LANE-001 to 005: before work and after a pause (2026-12-15)

Use the existing controller and private registry. There is no second scheduler,
public manifest, new research role, or automatic change of project ownership.
Examples below use `python verification/scripts/lane_control.py` at the
canonical root; the integration owner controls mutations. A scope may also
include `"depends_on": ["other-lane"]` for declared operational prerequisites.
Leave this optional list out for independent work. It neither imports a theorem
nor replaces hash-pinned inputs. Use a new scope for a changed dependency.

### 001: preflight before spending work

- Run `preflight --lane <id> --scope <private-json>` after registration and
  provisioning but before writing. Supply the same replay arguments as for
  authorization. This check takes the short controller lock, returns no grant
  and creates neither a request nor a validation checkout. Exit 2 means
  conflict or review required. Resolve named collisions with their owners.
  `authorize` repeats the check under that lock; it is the reservation, not
  preflight. A successful report is not an enduring all-clear.
- A second writer on the same current-base original, case alias or file/subpath
  conflict must wait, change scope or coordinate one writer. The same replay
  workspace cannot serve separate live grants. Independent replication may
  use a different output. Identical normalized task or question text is only
  a hint, not semantic deduplication. Stale path overlaps are reported;
  a moved base cannot be submitted or promoted without owner replay.
- Only exact, named generated readers or the bounded shard patterns in
  `lane_impact.py` are reported as shared rather than exclusively reserved.
  Append-only authorities and original evidence are not exceptions. Each
  checkpoint still supplies its full exact delta. Regenerate common readers
  from the new base during replay, never concatenate them or skip release.
  Already outstanding pre-contract work stays under its own review hold;
  no writes are inferred from old submissions.

### 002 and 004: select declared impact, not a smaller release gate

Use `impact --lane <producer>` or `impact --changed <relative-path>`; repeat
or combine selectors. The query follows declared downstream links, matching
local output/input paths and known external roots by registered identity.
It reports roles and phases. An external source is a reference, never a local
writer. Unknown IDs and declared cycles require correction. Frozen prerequisites
appear in `revisit` for owner review; no automatic thaw. A changed source can
require checking a reader even when that reader's own bytes are unchanged.

This is one pass over registry metadata and active grants, not constant time.
No discovery of other repositories, polling of old receipt bodies or rechecking
of unrelated working files is needed. Only the latest declared selectors
survive release in the registry. Earlier versions, pre-upgrade rows without
selectors, unregistered aliases, hidden references, dynamic dependencies and
in-flight changes may be missing. An empty answer is not proof of isolation.
Use the original authorities and full review on incomplete coverage. Actual
input checks, accepted history, release and fresh PDF gates stay mandatory.

### 003: owner-controlled transitions

`transition --lane <id> --event <event> --reason <text>` changes operational
state only. The default is ready. Registration, an active grant, submission
and a validated receipt remain separate facts. Receipt releases the matching
reservation, not the workspace. A legacy stored grant from an earlier base
does not grant permission on the current base.

- `pause` retains the grant and any outstanding submission; `resume` restores
  eligibility for fresh checks, not a previous PASS. A pause/resume during
  validation invalidates that pass. Scheduler reminders and recovery of a
  confirmed integration remain distinct from new validation.
- `complete` from ready or paused requires no outstanding submission. Confirm
  the writer has stopped and retained its work before releasing its scope.
  `freeze` from completed retains history. `reopen` from completed or frozen
  needs fresh authorization before writing. Neither completion nor freezing
  deletes a worktree, alters a claim or closes a research gate.
- If a validated fast-forward lost its receipt, a later submission can still
  be prepared but must not advance past the exact recovery HEAD. Resolve
  `RECONCILE_RECEIPT` with the original request's `receipt` first. Missing
  intent or dirty/mismatched Git state requires manual review, never a forced
  receipt. A stale submission alone does not trigger this barrier.
- Do not transition an external writer or a writer reserved for another
  lane's replay. Resolve the owner request first. After ambiguous interruptions
  inspect the existing request, approval and receipt before acting.

### 005: regression boundary

Run the two submission suites above plus `verification/tests/test_lane_impact.py`.
Use isolated Git fixtures for racing CLI calls, replay and interruptions.
Synthetic 1/10/100/1000-lane tests compare selected reachability with an
independent fixed point and count active contract reads versus frozen selectors.
These are not throughput guarantees or live multi-host tests.

## Commands

`python verification/scripts/lane_control.py register --lane <slug> --thread <id>
--role proof --repo <path>` registers a same-repo writer for provisioning.
Add `--workspace <path> --external` only for an independently governed repo.
`provision --lane <slug>` creates an isolated worktree at a pinned committed base.
`submit --lane <slug> --contract <digest> --head <commit>` submits that fixed checkpoint.
`tick` writes a compact operational status and pending actions.
`prepare --request <id>` makes a detached validation snapshot.
`promote --request <id>` runs release and strict PDF checks in that snapshot,
rechecks both HEADs and clean trees, and fast-forwards under the release lock.
Push/remote verification is the coordinating task's next explicit operation.
After bounded owner replay on a fresh base, `resubmit --request <old-id>
--contract <digest> --head <replacement-commit>` preserves the original request and marks it
superseded, without reporting integration. Never rebase a busy worker's index;
replay a fixed checkpoint in another worktree or coordinate its local checkpoint.
`block --lane <slug> --key <slug> --input <path> --review-at <UTC-ISO>
--reason <text>` registers a dependency review. Repeat `--input` as needed.
`review --key <lane:key> --review-at <UTC-ISO> --reason <evidence-and-budget>`
acknowledges review and pins the next input snapshot.
`ack --action <id> --state dispatching|sent --note <text>` records delivery.
`receipt --request <id>` checks the validation intent and exact main HEAD before marking a checkpoint integrated.
`python -m unittest discover -s verification/tests -p test_lane_control.py`
reproduces the tooling regression suite.

## Adversarial operational review

- Continuous dirty source: submission pins a commit, not filesystem contents;
  a detached validation worktree cannot observe later source edits. Scope is
  tooling isolation, not analytic verification.
- Failed or outdated submission: request-specific review, not a global queue
  stop. No automatic conflict resolution on append-only evidence.
- Concurrent controllers or watcher: OS-held locks release on process exit;
  a busy owner is not declared dead solely because a timeout elapsed.
- Duplicate messages and restart: deterministic action IDs, durable dispatch
  receipts and reconciliation of uncertain deliveries. Status timestamps are
  excluded from identity so routine polling does not create new work.
- New lanes: registration validates repository/workspace identity; role names
  do not silently grant claim promotion, external publication or goal creation.

Independent operational review is invited, especially of crash recovery,
checkout identity and concurrent checkpoint submission.

Checkout timestamps are not new PDF content: provisioning/validation may restore
PDF freshness only when BOTH source and PDF bytes exactly match an already fresh
pair in the source or canonical workspace. This changes filesystem timestamps
only. Changed/missing/stale pairs still require the original checkpoint checks.

Historical references to ignored `tmp/` evidence are preserved byte-for-byte in
`archive/portable-evidence/`, pinned by `verification/portable-evidence.json`.
Admission, provisioning and validation restore only missing targets, verify
SHA-256, and refuse any differing existing target. `doctor.py --fix` performs
the same bootstrap on an independently copied workspace. Historical exploration
records and their expected hashes are never rewritten to hide missing evidence.

Publication checks enumerate the Git-visible release surface. In particular,
the path-length check uses the same inventory as release_check, so an ignored
isolated checkout cannot cause a false central path-length failure. Public
tracked/new files retain the original path budget.

## Operational observations (SVA-007 through 012)

The trusted controller remains the sole writer. These observations convey no
authorization, scientific credit, successful deployment or permission to retry a
push. Old requests and receipts remain immutable. No host configuration changes.

* For an approved, outstanding request, run
  `python -B verification/scripts/lane_control.py shadow --request <id>`
  from the canonical checkout before promotion. The existing scope, linear
  history and current base must pass the admission check. The extra report
  reads raw per-commit path and mode changes, not candidate Python. It flags
  collisions, repeated edits and sensitive surfaces. A single new calculation
  shape is at most a prompt for manual review. It does not prove isolation of
  imports, commands, evidence, discovery or generated readers. Keep unresolved
  cases under full review. Never exempt scripts, change a grant or drop a gate
  based on this report. The observation is optional, not part of authorization.
* For an integrated request after an authorized push (or ambiguous response), run
  `python -B verification/scripts/lane_control.py --timings observe-remote --request <id> --remote <name>`.
  Pin a credential-free HTTPS endpoint or absolute local fixture path via
  the existing private deployment configuration. Conflicting fetch/push
  destinations, URL rewrites, drift or ambiguous responses are not success.
  The controller releases its lock during network I/O and pins inputs again
  before writing a fresh event under `internal/lane-control/deliveries/`.
  MATCH means the exact observed main tip only. MISMATCH, UNVERIFIED, exit
  failure or missing output requires fresh readback and owner review, never
  blind retransmission. A lost response is not proof the push failed.
  Match by request, validated digest, tree and expected commit. Require the
  separate strict result for that commit. CI and deployed revision each need
  their own evidence. A historical MATCH is not a live check.
* `--timings` before a controller verb or beside the explicit strict
  baseline switch on check_research_continuity.py records optional, private
  monotonic intervals in `internal/lane-control/timings/`. Compare the UTC
  submission and start stamps separately from execution (including manual
  review and queue delay); do not subtract monotonic clocks across processes.
  The union excludes lock-held wrappers. Child doctor/release times are inside
  the parent interval. Keep network delivery, external waiting and missed spans
  distinct. A trace is neither a validator nor a gate receipt. No result cache.
* The two full snapshots before and after validation stay serial. Both roots
  retain their own stage, path, mode, actual bytes and Git blob identity.
  Measure experiments in alternating orders on fixed clean inputs, report
  initial and repeated reads separately, and reject any per-root discrepancy.
  No stat-only shortcut, cross-root fingerprint reuse or ABA protection claim.
* `lane_timings.preview_batches` is a pure planning boundary, not a scheduler.
  Only read-only requests already waiting at the same explicit pre-capture
  barrier with identical host, authority, tool, policy, scope and generation
  can form a group. Unknowns and late arrivals are separate. A host owner
  would still have to enforce freshness, cancellation, invalidation, individual
  responses and restart. There is no automatic joining, cleanup or replacement
  of required start/end inspections, job registration or closeout here.

To recover, leave diagnostics off and retain the original gates. Never retry
failed validation as an optimization. Test in isolated repositories with
`python -B -m pytest -p no:cacheprovider -q verification/tests/test_lane_delivery.py verification/tests/test_lane_shadow.py verification/tests/test_lane_timings.py verification/tests/test_sva_inventory.py verification/tests/test_strict_runtime.py`
alongside the existing submission and impact suites.
