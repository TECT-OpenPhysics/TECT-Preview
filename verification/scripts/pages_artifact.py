"""Publish a Pages job output only after this upload is visible to the run."""

import argparse
import json
import os
import re
import subprocess
import time

__version__ = "1.0.0"
__first_issued__ = "2026-12-15"
__version_issued__ = "2026-12-15"


def list_uploads(endpoint):
    # gh authenticates with the step's read-only GH_TOKEN. Do not log responses.
    result = subprocess.run(["gh", "api", endpoint], check=True, stdout=subprocess.PIPE, timeout=15)
    return json.loads(result.stdout)


def confirm(name, artifact_id, *, fetch=list_uploads, pause=time.sleep):
    run = os.environ["GITHUB_RUN_ID"]
    attempt = os.environ["GITHUB_RUN_ATTEMPT"]
    if (not re.fullmatch(r"github-pages-[1-9][0-9]*-[1-9][0-9]*", name)
            or name != f"github-pages-{run}-{attempt}"
            or not re.fullmatch(r"[1-9][0-9]*", artifact_id)):
        raise ValueError("Missing or invalid Pages upload identity")

    repo = os.environ["GITHUB_REPOSITORY"]
    endpoint = f"repos/{repo}/actions/runs/{run}/artifacts?name={name}"
    # Only retry a valid empty lookup, never the upload or a deployment request.
    for delay in (0, 1, 2, 4, 8, 16):
        if delay:
            pause(delay)
        data = fetch(endpoint)
        rows = data["artifacts"]
        if data["total_count"] == 0 and rows == []:
            print("Waiting for uploaded Pages artifact to become visible", flush=True)
            continue
        if data["total_count"] != 1 or not isinstance(rows, list) or len(rows) != 1:
            raise ValueError("Ambiguous Pages artifact listing")
        row = rows[0]
        if (row["name"] != name or row["id"] != int(artifact_id)
                or row["expired"] is not False or row["size_in_bytes"] <= 0):
            raise ValueError("Mismatched, expired or empty Pages upload")
        return name
    raise TimeoutError("Pages upload still absent; rerun the build, not an unchecked deploy")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm", action="store_true", help="check this Actions upload")
    parser.add_argument("--selftest", action="store_true", help="offline workflow tests")
    args = parser.parse_args()
    if not args.confirm or args.selftest:
        import unittest
        from pathlib import Path

        tests = unittest.defaultTestLoader.discover(
            str(Path(__file__).resolve().parents[1] / "tests"), "test_ci_evidence_bootstrap.py")
        result = unittest.TextTestRunner().run(tests)
        assert result.testsRun and result.wasSuccessful()
        return int(not result.testsRun or not result.wasSuccessful())
    name = confirm(os.environ["PAGES_ARTIFACT"], os.environ["PAGES_ARTIFACT_ID"])
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        print(f"artifact_name={name}", file=output)
    print(f"Validated Pages upload {name} (ID {os.environ['PAGES_ARTIFACT_ID']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
