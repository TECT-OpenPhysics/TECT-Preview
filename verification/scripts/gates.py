"""gates.py -- single source of truth for the generated-surface sync gates.

Both doctor.py (workspace readiness) and release_check.py (publication gate)
import SYNC_GATES, so the gate list can never drift between them. The
2026-06-09 doctor/release_check divergence (release_check gained index /
changelog / dossier gates that doctor.py never received) is the exact failure
mode this module prevents.

regen_all.py imports REGEN_ORDER to refresh every generated surface in
dependency order (build_catalog LAST, as it indexes everything else).

Each entry is (label, [script, *args]) with a BARE script name; each caller
prefixes the path it needs (doctor: SCRIPTS/<name>; release_check:
verification/scripts/<name>).
"""
__version__ = "1.11.0"

# Strict-only calculation metadata: share *only* the pure AST analysis of a
# freshly read Python source. Both consumers enumerate all physical inputs,
# build diagnostics and decide independently. Everything else always runs.
STRICT_AST_GATE = ("code-discipline", ("check_code_discipline.py", "--check"))

# --check sync gates (generated surface == its source). Order is display-only.
SYNC_GATES = [
    ("ledger",    ["lint_claims.py", "--render", "--check"]),
    ("catalog",   ["build_catalog.py", "--check"]),
    ("lineage",   ["build_lineage.py", "--check"]),
    ("index",     ["build_index.py", "--check"]),
    ("todo",      ["todo.py", "--check"]),
    ("changelog", ["changelog.py", "render", "--check"]),
    ("changelog-integrity", ["changelog.py", "verify"]),
    ("dossier",   ["build_dossier.py", "--check"]),
    ("exploration-integrity", ["exploration.py", "verify"]),
    ("portable-evidence", ["portable_evidence.py"]),
    ("exploration-time", ["check_exploration_time.py"]),
    ("observation-inverse", ["check_obs_inverse.py"]),
    ("research-continuity", ["check_research_continuity.py"]),
    ("evidence-review", ["check_evidence_review.py"]),
    ("direction-control", ["check_direction_control.py"]),
    ("legacy-research", ["legacy_research.py", "build", "--check"]),
    ("legacy-search-contract", ["legacy_search.py", "selftest"]),
    ("proof-evidence-map", ["build_proof_evidence_map.py", "--check"]),
    ("management-indexes", ["build_management_indexes.py", "--check"]),
    ("aggregate-consumers", ["check_aggregate_consumers.py"]),
    ("protocol-single-source", ["check_protocol_single_source.py"]),
    ("lean-toolchain", ["lean_toolchain_check.py", "--metadata"]),
    (STRICT_AST_GATE[0], list(STRICT_AST_GATE[1])),
    ("website-smoke", ["check_website.py"]),
]

# Write (non-check) invocations, in dependency order. build_catalog is LAST
# because it indexes every other generated file.
REGEN_ORDER = [
    ["lint_claims.py", "--render"],
    ["build_lineage.py"],
    ["build_index.py"],
    ["build_dossier.py"],
    ["changelog.py", "render"],
    ["todo.py", "render"],
    ["legacy_research.py", "build"],
    ["build_proof_evidence_map.py"],
    ["build_management_indexes.py"],
    ["build_catalog.py"],
]
