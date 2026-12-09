# Render Control V2 — per-shard notifications

Purpose: reduce the gap between GitHub outputs and ChatGPT review, without a separate waiting runner, video rendering, external servers, or production changes.

## Architecture

- V1 status.py: read-only snapshot of jobs, active/failed steps, and available artifacts.
- V2 notify.py: run immediately after successful upload or failed workload step, in the existing runner.
- Issue #2: one subscribed inbox. The messages contain only run/shard identifiers, timestamp, status and artifact links.
- Native Actions notifications: terminal workflow status and failures not handled by the in-job reporter.
- ChatGPT: reads run and artifact state when a conversation turn is active, downloads new results when relevant. There is no guaranteed wake-up or automatic artifact pickup in an inactive chat.

## Integration contract

Use only trusted repository-owned workflows and code. The reporting job or shard must have contents: read, actions: read, issues: write, with GH_TOKEN set from github.token. The script is restricted to this repository and issue #2. Do not run untrusted pull-request code with write permissions.

After a successful upload-artifact action (id: output), pass its artifact-id output as ARTIFACT_ID through the step environment:
```sh
python3 tools/render-control/notify.py --shard UNIQUE_SHARD_ID --event artifact --artifact-id "$ARTIFACT_ID"
```
A successful message means the API verified an available artifact in the selected run; it does not mean job finalization or quality approval.

For a failed workload step, use an always() condition and check the step's actual outcome. Pass a fixed stage label (not raw command output):
```sh
python3 tools/render-control/notify.py --shard UNIQUE_SHARD_ID --event failure --stage "Render workload"
```
In production, notification transport errors should be logged separately from workload failure and must not cause successful rendered output to be discarded. Do not rerun a render just because a comment post failed.

The duplicate key is run ID + run attempt + shard + event. Only one writer per key; sequential retry is suppressed, but this is not atomic exactly-once across competing writers. A rerun attempt may legitimately send a new notice. This test does not cover runner death, cancellation, permission denial, or artifact API delay. Those cases require terminal-run reconciliation. No automatic retry of failed workloads.

## Smoke-test acceptance

Workflow render-control-v2-test.yml runs only on this test branch when the workflow file changes. It produces one tiny text artifact, invokes notification twice, then deliberately fails a separate job and invokes the failure notification twice. The final verification checks one comment per event and the actual job results. Overall workflow failure is expected. No production integration or video render is included.

Test run: https://github.com/18032010thanh-stack/watermelon-zack-cloud/actions/runs/48261330361
Observed artifact creation: 2026-12-09 08:29:43 UTC.
Artifact notice: 08:29:47 UTC (4 seconds between reported timestamps).
Failed-step notice: 08:30:07 UTC.
These are GitHub timestamps, not notification receipt times on the user's device or ChatGPT.
