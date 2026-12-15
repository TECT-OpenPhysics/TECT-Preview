# =============================================================================
# commit_watcher.ps1 - Windows-side auto-commit daemon for the TECT repository
# Version: 1.9.0 -- scoped staged-tree and recovery guard, 2026-12-15
#   1.9.0: staged blob checks, raw input identity, queue freeze, in-flight
#     receipt and post-commit parent/tree verification. Empty diff is a hold.
#   1.8.0: per-worktree OS lock, source fingerprint recheck, fail on PDF build
#     errors, bundled Python fallback. Canonical integration pushes separately.
#   1.7.0 (2026-07-23): remove ambient-PATH dependence. Prefer the adjacent
#     external repository venv, then the workspace venv, then python on PATH;
#     resolve Git from PATH or the Codex bundled runtime. Fail before touching
#     the queue when either executable is unavailable. This prevents false
#     EMPTYDIFF moves and release-gate drift under desktop-agent shells.
#   1.6.0 (2026-06-22): `git add` resilient to Google-Drive sync races
#       (--ignore-errors + 5x retry with 3s settle); .gitignore extended to
#       all Drive/transient artifacts so the operator need not pause sync.
#   1.5.0 (2026-06-12): commit message passed via temp file + `git commit -F`
#     instead of inline `-m $msg`. Root cause of the 2026-06-12 failure: a
#     queued message containing embedded double quotes ('"3M g_3"') broke
#     PowerShell's native-argument quoting, so git received the message tail
#     as a PATHSPEC ("error: pathspec ... did not match any file(s)") and the
#     commit failed with the queue left intact. -F is robust against quotes,
#     newlines and special characters; the temp file lives inside internal/
#     (P0, gitignored) and is removed after the attempt.
#   1.4.0 (2026-06-10): pre-commit NOTE-PDF build -- run verify_note_pdfs.py
#     --build before staging, so every CURRENT note enters history with a fresh
#     PDF (operator-side, no sandbox 44s timeout). Closes the recurring missing-
#     PDF defect systemically. release_check/doctor report it as an advisory.
#   1.3.0 (2026-06-09): pre-commit RELEASE gate -- run release_check.py before
#     every commit; refuse (queue left intact) on failure. Closes the commit-
#     time enforcement gap: no stale/broken tree can enter history. Portable
#     because the watcher is a tracked file (unlike .git/hooks). The gate list
#     is single-sourced in gates.py (doctor + release_check + watcher agree).
#   1.2.0 (2026-06-07): BATCH-DRAIN (systemic fix for the recurring stuck-queue).
#     The whole pending queue is now committed as ONE commit with a COMBINED
#     message, instead of one commit per JSON. Root cause of the recurrence:
#     `git add --all` per JSON meant that with N>1 pending, the first commit
#     swept ALL changes and the remaining JSONs hit "nothing to commit"
#     (exit 1) -> stranded in the queue forever, and their messages were lost
#     from history (content folded under the oldest message). This happened
#     repeatedly (2026-06-06 / 2026-06-07). Batch-drain eliminates it:
#       - all pending JSONs are staged once (`git add --all`) and committed once
#         with a numbered combined message (per-entry detail stays in CHANGELOG);
#       - if there is NO staged diff (content already committed by an earlier
#         run), the pending JSONs are moved to done/ with an EMPTYDIFF- marker
#         instead of being stranded;
#       - all drained JSONs move to done/ only on commit success (rc=0).
#   1.1.2 (2026-06-06): git add --all via call operator (-A token mangled).
#   1.1.1 (2026-06-06): FIX git add -A splat bug; move to done/ only on rc=0.
#   1.1.0 (2026-06-06): pre-commit JSON-integrity gate.
#
# WHY: the AI collaborator's sandbox cannot run git (the mount blocks the
# unlink operations git requires), so the AI writes a commit-request JSON into
# internal/commit-queue/ (gitignored, P0) and this operator-side script commits
# with the maintainer signature.
#
# USAGE (from the repository root):
#   .\verification\scripts\commit_watcher.ps1            # watch loop (10 s)
#   .\verification\scripts\commit_watcher.ps1 -Once      # drain queue once
#
# Request format: { "message": "<commit message>", "paths": ["-A"] }
# -A authorizes the current whole-tree batch. Explicit paths must match exactly.
# SAFETY: refuses to run outside a git worktree; refuses empty messages;
# never pushes (push stays a manual operator action).
# =============================================================================
param([switch]$Once)

$repo = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $repo
if (-not (Test-Path (Join-Path $repo ".git"))) {
    Write-Error "Not a git repository root: $repo"; exit 1
}

$externalVenvPython = Join-Path "${repo}.venv" "Scripts\python.exe"
$workspaceVenvPython = Join-Path $repo ".venv\Scripts\python.exe"
$bundledPython = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
$pythonExe = if (Test-Path -LiteralPath $externalVenvPython) {
    $externalVenvPython
} elseif (Test-Path -LiteralPath $workspaceVenvPython) {
    $workspaceVenvPython
} elseif (Test-Path -LiteralPath $bundledPython) {
    $bundledPython
} elseif ($pythonCommand) {
    $pythonCommand.Source
} else {
    $null
}

$gitCommand = Get-Command git -ErrorAction SilentlyContinue
$runtimeRoot = Join-Path $env:USERPROFILE ".cache\codex-runtimes"
$primaryBundledGit = Join-Path $runtimeRoot "codex-primary-runtime\dependencies\native\git\cmd\git.exe"
$fallbackBundledGit = @(
    Get-ChildItem -Path (Join-Path $runtimeRoot "*\dependencies\native\git\cmd\git.exe") `
        -File -ErrorAction SilentlyContinue | Select-Object -First 1
)
$gitExe = if ($gitCommand) {
    $gitCommand.Source
} elseif (Test-Path -LiteralPath $primaryBundledGit) {
    $primaryBundledGit
} elseif ($fallbackBundledGit.Count -gt 0) {
    $fallbackBundledGit[0].FullName
} else {
    $null
}

if (-not $pythonExe) {
    Write-Error "Python not found in ${repo}.venv, workspace .venv, or PATH; queue untouched."
    exit 1
}
if (-not $gitExe) {
    Write-Error "Git not found on PATH or in the Codex bundled runtime; queue untouched."
    exit 1
}

$queue = Join-Path $repo "internal\commit-queue"
$done  = Join-Path $queue "done"
New-Item -ItemType Directory -Force -Path $done | Out-Null
Write-Host "[commit-watcher] watching $queue (Ctrl+C to stop)"
Write-Host "[commit-watcher] tools: python=$pythonExe; git=$gitExe"

function Move-ToDone($file, $prefix) {
    $stamp = (Get-Date -Format "yyyyMMdd-HHmmss")
    Move-Item -LiteralPath $file.FullName -Destination (Join-Path $done "$stamp-$prefix$($file.Name)") -ErrorAction Stop
}

function Process-Queue {
    # One checkpoint writer per worktree. OS ownership ends on process exit;
    # another process must never steal the lock because a wall-clock TTL passed.
    $lockDir = Join-Path $repo "internal\lane-control\locks"
    New-Item -ItemType Directory -Force -Path $lockDir | Out-Null
    try {
        $releaseLock = [System.IO.File]::Open((Join-Path $lockDir "release.lock"),
            [System.IO.FileMode]::OpenOrCreate, [System.IO.FileAccess]::ReadWrite,
            [System.IO.FileShare]::None)
    } catch {
        Write-Warning "[commit-watcher] release owner busy; this queue remains pending."
        return
    }
    try { Process-QueueLocked } finally { $releaseLock.Dispose() }
}

function Process-QueueLocked {
    $marker = Join-Path $queue ".in-flight"
    if (Test-Path -LiteralPath $marker) {
        Write-Warning "[commit-watcher] interrupted attempt; reconcile HEAD, pinned receipt and queue before retry."
        return
    }
    if (-not @(Get-ChildItem -Path $queue -Filter *.json -File -Force -ErrorAction Stop).Count) { return }

    $guard = "verification/scripts/staged_guard.py"
    $queuePin = & $pythonExe -B $guard queue
    if ($LASTEXITCODE -ne 0 -or -not $queuePin) { return }
    $pending = @(Get-ChildItem -Path $queue -Filter *.json -File -Force -ErrorAction Stop | Sort-Object Name)
    & $pythonExe -B $guard preflight
    if ($LASTEXITCODE -ne 0) { return }
    # collect (file, message) pairs; drop empty-message requests (left in queue)
    $items = @()
    foreach ($f in $pending) {
        $req = Get-Content -LiteralPath $f.FullName -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json -ErrorAction Stop
        if (-not $req.message -or $req.message.Trim().Length -eq 0) {
            Write-Warning "[commit-watcher] skip (empty message): $($f.Name) -- left in queue."
            return
        }
        $items += [pscustomobject]@{ File = $f; Message = $req.message }
    }
    if ($items.Count -eq 0) { return }

    # pre-commit NOTE-PDF build: every current note must enter history with a fresh
    # PDF. Build missing/stale ones now (operator-side; no sandbox timeout).
    & $pythonExe verification/scripts/verify_note_pdfs.py --build | Out-Host
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "[commit-watcher] PDF build failed; queue remains pending."
        return
    }

    $prospective = & $pythonExe -B $guard scope
    if ($LASTEXITCODE -ne 0 -or $prospective -ne $queuePin) { return }

    # stage the whole tree; resilient to Google-Drive sync races. Drive briefly
    # creates then deletes temp files (e.g. .tmp.driveupload/*) during sync; if one
    # vanishes mid-add, git errors. .gitignore skips the known temp dirs, and this
    # retry lets Drive settle so the operator need not pause sync manually.
    $added = $false
    for ($try = 1; $try -le 5; $try++) {
        & $gitExe add --all --ignore-errors
        if ($LASTEXITCODE -eq 0) { $added = $true; break }
        Write-Warning "[commit-watcher] git add transient error (attempt $try/5; likely Google Drive sync) -- retrying in 3s..."
        Start-Sleep -Seconds 3
    }
    if (-not $added) {
        Write-Warning "[commit-watcher] git add --all still failing after 5 tries; queue left intact. Briefly pause Google Drive sync, then re-run -Once."
        return
    }

    $liveQueue = & $pythonExe -B $guard queue
    if ($LASTEXITCODE -ne 0 -or $queuePin -ne $liveQueue) {
        Write-Warning "[commit-watcher] queue changed during staging; review required."
        return
    }

    # is there anything to commit?
    & $gitExe diff --cached --quiet
    if ($LASTEXITCODE -notin @(0, 1)) { return }
    $hasDiff = ($LASTEXITCODE -eq 1)
    if (-not $hasDiff) {
        Write-Warning "[commit-watcher] empty diff: verify prior commit and reconcile the pending request."
        return
    }

    # pre-commit RELEASE gate (single source: release_check.py = the publication
    # gate; gate list in gates.py). Refuse to commit a stale/broken tree.
    $verified = & $pythonExe -B $guard pin
    if ($LASTEXITCODE -ne 0 -or -not $verified -or $verified.Split(':')[2] -ne $queuePin) { return }
    $sourceFingerprint = & $pythonExe verification/scripts/lane_control.py fingerprint
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "[commit-watcher] cannot pin source snapshot; queue remains pending."
        return
    }
    & $pythonExe verification/scripts/release_check.py | Out-Host
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "[commit-watcher] BLOCKED: release_check failed (stale generated surface or hygiene/policy error). Queue left intact -- run python verification/scripts/regen_all.py (or fix the reported error), then re-run."
        return
    }

    $afterFingerprint = & $pythonExe verification/scripts/lane_control.py fingerprint
    if ($LASTEXITCODE -ne 0 -or $sourceFingerprint -ne $afterFingerprint) {
        Write-Warning "[commit-watcher] source/index changed during verification; retry this checkpoint after its writer settles."
        return
    }

    $recheck = & $pythonExe -B $guard pin
    if ($LASTEXITCODE -ne 0 -or $verified -ne $recheck) {
        Write-Warning "[commit-watcher] changed inputs, queue or staged tree; request preserved."
        return
    }

    # build the commit message: single -> as-is; multiple -> numbered batch
    if ($items.Count -eq 1) {
        $msg = $items[0].Message
    } else {
        $msg = "Batch commit: $($items.Count) queued change sets (per-entry detail in CHANGELOG).`n"
        for ($i = 0; $i -lt $items.Count; $i++) {
            $msg += "`n[$($i + 1)/$($items.Count)] " + $items[$i].Message + "`n"
        }
    }

    # v1.5.0: pass the message via a temp file (-F). Inline -m breaks when the
    # message contains double quotes (PowerShell native-arg quoting); -F is
    # robust against quotes/newlines. Temp file is P0 (inside internal/).
    $msgFile = Join-Path $queue ".commit-msg.tmp"
    [System.IO.File]::WriteAllText($msgFile, $msg, (New-Object System.Text.UTF8Encoding($false)))
    & $pythonExe -B $guard begin --expected $verified
    if ($LASTEXITCODE -ne 0) { return }
    & $gitExe -c user.email="jtkor@outlook.com" -c user.name="Jusang Lee" commit -F $msgFile
    $rc = $LASTEXITCODE
    Remove-Item $msgFile -ErrorAction SilentlyContinue
    if ($rc -eq 0) {
        & $pythonExe -B $guard committed --expected $verified
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "[commit-watcher] commit exists but receipt failed. Inspect HEAD before retry."
            return
        }
        foreach ($it in $items) { Move-ToDone $it.File "" }
        Move-ToDone (Get-Item -LiteralPath $marker -Force) "VERIFIED-"
        $head = $items[0].Message.Substring(0, [Math]::Min(72, $items[0].Message.Length))
        Write-Host "[commit-watcher] committed $($items.Count) change set(s) in one commit: $head..."
    } else {
        Write-Warning "[commit-watcher] git commit failed; queue left intact (no JSON moved)."
    }
}

if ($Once) {
    Process-Queue
    if ((Test-Path -LiteralPath (Join-Path $queue ".in-flight")) -or @(Get-ChildItem -Path $queue -Filter *.json -File -Force -ErrorAction Stop).Count) { exit 1 }
    exit 0
}
while ($true) { Process-Queue; Start-Sleep -Seconds 10 }
