# Render Control V3: recovery and verified artifact reuse

Infrastructure only. Extends V1 status and V2 notifications. No production workflow changes and no video render.

## Failure Recovery

`recovery_plan.py` is read-only. It reads a V1 status snapshot or queries a specific run. It preserves successful jobs, excludes skipped jobs, waits for active jobs, and distinguishes failures needing review from a candidate for a native targeted rerun.

```sh
python3 tools/render-control/recovery_plan.py --snapshot status.json --evidence evidence.json
```

Evidence JSON is keyed by the exact failed job ID. Each record contains job_id, run_attempt, classification, and a source pointing to the actual diagnostic log. Confirm evidence manually; the planner does not authenticate an assertion about a log. Allowed transient classifications: confirmed_network_timeout, confirmed_runner_startup, confirmed_service_unavailable. Invalid input, checksum mismatch, OOM, code error, permission denial, expired assets and quality failure are FIX_FIRST, not retries. Unknown failure: REVIEW. A still-active run: REVIEW_NOW. A run at attempt 2 or later: no further retry candidate. The attempt cap is per workflow run, intentionally conservative.

Do not treat every failed setup or timeout as transient. Refresh run status and read the failed log immediately before requesting the native rerun of a selected failed job. Dependent jobs may rerun, so check their dependency graph and preserve independent successful outputs. Never retry a render solely because a notification failed. No automatic rerun endpoint calls in this planner.

## Artifact Manager

```sh
# Read-only plan from a specific run, with a persistent local directory:
python3 tools/render-control/artifact_manager.py --run RUN_ID --root CACHE_DIR
# Explicitly fetch one new artifact:
python3 tools/render-control/artifact_manager.py --run RUN_ID --root CACHE_DIR --sync ARTIFACT_ID
# Or use an already downloaded connector ZIP, with the corresponding saved API snapshot:
python3 tools/render-control/artifact_manager.py --snapshot status.json --root CACHE_DIR --ingest ARTIFACT_ID existing.zip
```

Network mode requires GitHub API access, GH_TOKEN and gh for downloads. ChatGPT can obtain the ZIP through its GitHub connector and use the offline ingest path instead. Keep receipts beside archives in a persistent, private location. The key is repository/run ID/artifact ID, not the name or attempt number. Retrying a run does not invalidate an unchanged artifact ID. New artifact IDs never reuse old same-name bytes. Check SHA256, API digest and size, ZIP CRC at ingest. For an existing validated receipt, check identity, actual file size and SHA256 before reuse. An expired artifact with valid local bytes is reusable; expired without valid bytes is unavailable. Corruption triggers a new download when remote is still available. Manual ingest requires API SHA256. A trusted gh download without an API digest records that remote digest verification was unavailable.

Single writer per cache directory; atomic ZIP and receipt replacement, no extraction. Local receipts are evidence of byte integrity, not media decode or visual quality. Cross-chat cache persistence is not automatic; validate access to both ZIP and receipt before reusing. No access tokens are written to reports or receipts.

## Test

Workflow render-control-v3-test.yml runs only when its own file changes on render-control-v3. It downloads a small real GitHub ZIP, checks reuse without another acquisition, simulates corruption and verifies replacement. An independent job deliberately exits 42 on the first attempt, succeeding on attempt two. The verification job tests policy and compares all attempt job IDs plus the retained artifact. First-attempt failure is expected. Actual recovery must be triggered with a native targeted rerun; never rerun a real production job as part of this test.

## Continuation

No video production. Next infrastructure tasks after V3: compact performance reports from existing logs; scheduler based on measured critical path; stable runtime/cache; notification reconciliation for dead runners and canceled jobs. ChatGPT cannot automatically wake from GitHub issue comments without a supported event bridge. Do not claim guaranteed delivery into idle chat.
