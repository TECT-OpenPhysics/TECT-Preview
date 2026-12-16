# TECT — Topological Energy Condensate Theory

**A verification-first research programme toward a unified field theory.**

Maintainer: Jusang Lee (jtkor@outlook.com) · Bootstrapped: 2026-06-05

---

## Start here

[TECT-Preview](https://github.com/TECT-OpenPhysics/TECT-Preview) is the
active research repository. [TECT-Legacy](https://github.com/TECT-OpenPhysics/TECT-Legacy)
is the legacy publication, not the current proof ledger.

- [Current status and open gates](management/INDEX.md) · [Claim tiers](CLAIMS.md) ·
  [Proof evidence](theory/proof-evidence/INDEX.md) · [Failed routes](negative-results/INDEX.md)
- [Publication boundaries](governance/publication-tiers.md): P0 is private
  and excluded. P1 is the public verification record. P2 presents selected
  P1 material; publication does not strengthen a claim.
- [Review and reproduction](#quickstart-for-reviewers) · [License and citation](#license-and-citation)

## Research scope and boundaries

**TECT owns the microscopic theory.** Its authoritative claim records contain derivations from TECT variables and dynamics, their hypotheses, and failed routes. A clock readout in time already assumed by a model does not establish the emergence of time.

Related programmes: [Yang–Mills](https://github.com/TECT-OpenPhysics/Yang-Mills) (independent continuum Yang–Mills); [TECT Evidence](https://github.com/TECT-OpenPhysics/TECT-Evidence) (reproduction and observational discrimination); [TECT-YM](https://github.com/TECT-OpenPhysics/TECT-YM) (fixed-spacing Wilson results and the TECT–Wilson bridge).

Keep the source theorem in its owning project. When reusing a result, cite the exact revision and state the conditions under which it applies. A cross-project link is not a proof of transfer.

## AI assistance and research responsibility

We use AI to organize research materials, draft and check calculations and proofs, and help manage GitHub discussions and reviews. AI output or agreement between models does not substitute for independent human review. The research maintainer is responsible for public claims and decisions about corrections. Each result states what was checked and what remains open.

Review records distinguish **AI-assisted review**, **direct verification of a specific result**, and **independent human review**. These labels describe how the work was checked; they do not upgrade a claim.

## Positioning (binding, honest-scope)

TECT is operated as a **Unified Classical Field Theory (UCFT) / partial-TOE research
programme**. No TOE-level claim is made at the programme level; the TOE statement is
managed as an explicit **Master Theorem** decomposed into sector theorems with a
tracked dependency DAG (see `GOVERNANCE.md` §1). Every result is registered as a
**claim card** with a precise statement, pinned scope, dependency list, evidence
grade, falsification gate, and maturity tier. Nothing in this repository should be
read as stronger than its registered tier.

The operating principle of this repository:

> Do not make TECT look complete. Make TECT impossible to misunderstand.

## What is in this repository

| Path | Content | Publication tier |
|---|---|---|
| `management/INDEX.md` | Bounded current task, gate, result, and reader dashboard -- start here for live work | P1 |
| `CLAIMS.md` | Master claim ledger (auto-generated — start here) | P1 |
| `theory/proof-evidence/INDEX.md` | Compact proof-evidence entry with targeted lookup commands; complete compatibility maps remain under `theory/` and `verification/` | P1 |
| `catalog/INDEX.md` | Compact current artefact catalog; machine manifest/shards in `verification/catalog/` | P1 |
| `changelog/INDEX.md` | Compact current change history; append-only authority in `changelog/log.jsonl` | P1 |
| `results/INDEX.md` | Compact reusable-result index; full curated authority in `RESULTS-LEDGER.md` | P1 |
| `negative-results/INDEX.md` | Compact failed-route and audit index; full authority in `negative-results/registry.md` | P1 |
| `explorations/log.jsonl` | Append-only proof-route decisions: checks, failures, boundaries, and revisit conditions | P1 |
| `strategy/` | Non-tier-bearing strategy / analysis / decision-rationale notes (route planning, impact studies) | P1 |
| `ROADMAP.md` | Long-form staged roadmap and historical planning narrative; live priority is in `management/INDEX.md` | P1 |
| `GOVERNANCE.md` | Operating constitution (tiers, gates, registration rules) | P1 |
| `REVIEWING.md` | How to review or attack TECT in 30 minutes | P1 |
| `governance/` | Detailed binding policies | P1 |
| `claims/` | One folder per claim: card + `status.json` + proof notes (`notes/`) + run artefacts (`runs/`) + development lineage (`LINEAGE.md`, generated; `lineage-narrative.md`, curated) — the complete verification package | P1 |
| `theory/` | Layer-2 synthesis: consolidated sector expositions citing claim IDs at registered tiers | P1 |
| `verification/` | Claim linter, verification scripts, tests | P1 |
| `codes/` | Numerical codes by domain (vacuum, topology, gravity, flavor, cosmology) | P1 |
| `predictions/` | Prediction ledger with input-freeze protocol | P1 |
| `negative-results/` | Registry of failed branches and retracted claims | P1 |
| `reviews/` | External review rounds and errata | P1 |
| `publish/website/` | Website-bound curated content (generated from claims) | P2 |
| `publish/papers/` | Paper manuscripts, one folder per paper | P2 |
| `archive/` | Curated migration target for the legacy corpus (2024–2026) | P1 |
| `internal/` | Local-only working area — **never synced to GitHub** | P0 |

Publication tiers P0/P1/P2 are defined in `governance/publication-tiers.md`.

## Quickstart for reviewers

Use the [recorded dependencies](requirements.txt) and [setup instructions](SESSION.md).
The ledger checks structure, not mathematical truth. For example,
`python -B -X utf8 verification/scripts/geo010_survival.py --geometry-only`
checks the finite geometry against a stored enclosure. Omit the flag to
rebuild the orbit and repeat the independent numerical comparisons.
[R-601](strategy/physical-candidates/T-055-GEO-010-result-v1.json) is one
finite preparation, cutoff and time window. It does not supply a common
production dynamics, uniform limit estimates or a calibrated physical clock.
Physical spacetime, gravity, QFT and a unified theory remain unproved.

```bash
# 1. Validate the claim ledger (schema, DAG, tier-monotonicity)
python verification/scripts/lint_claims.py

# 2. Read bounded current state, then the master claim ledger
#    management/INDEX.md — live tasks, cited gates, and reader routes
#    CLAIMS.md           — every claim, its tier, falsifier, and open gates

# 2b. Search the complete proof evidence map by an exact ID
rg -n "<claim-result-gate-or-exploration-id>" theory/proof-evidence-map.md

# 2c. Search the append-only route-decision source
python verification/scripts/exploration.py search --claim <ID>

# 3. Pick a claim and try to break it
#    claims/<ID>/claim.md  — statement, scope, falsifier, reproduction command
```

See `REVIEWING.md` for the recommended attack surface.

## Relationship to the legacy corpus

Selected historical material is indexed and rechecked for each proposed
use. An archived reference alone is not an admitted premise. See the
[legacy research policy](governance/legacy-research-knowledge-base.md).

## License and citation

Original public material that the rights holder can license is available
under [CC BY 4.0](governance/LICENSE) (SPDX: `CC-BY-4.0`).
Private material is excluded. Third-party content, data, dependencies
and separately licensed items retain their own terms and notices.
No grant is implied for material of uncertain origin or licensing authority.

Cite Jusang Lee, *TECT-Preview: Topological Energy Condensate Theory*,
the claim or result ID, file path and exact commit used. For example:
[R-601, result card at commit ecddc4f80](https://github.com/TECT-OpenPhysics/TECT-Preview/blob/ecddc4f80f3e088f5d82f3af4e95b4118779ad35/strategy/physical-candidates/T-055-GEO-010-result-v1.json).
When reusing covered material, credit the author, link the source and
[license](https://creativecommons.org/licenses/by/4.0/), and indicate changes.

## Language policy

All tracked files are English-only. Korean is reserved for the conversational
layer with AI collaborators and never appears in tracked content.
