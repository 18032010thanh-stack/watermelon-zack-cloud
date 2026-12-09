# Render Control v1

Infrastructure-only tool. No video render is triggered by this directory.
Production branches are unchanged.

## Chat operation
- Save repo, run ID, dispatch commit and expected outputs when a workflow starts.
- In the next active chat turn, query the jobs and artifacts together, before unrelated work.
- Show active/failed steps and available artifact IDs. Download only new/missing requested files.
- Recheck before ending an active turn when useful; no rapid duplicate polls.
- Never claim an idle chat is automatically monitoring GitHub.

## Standalone status
On a machine with Python 3 and access to the repository's Actions API:
```sh
python3 tools/render-control/status.py --repo 18032010thanh-stack/watermelon-zack-cloud --run RUN_ID --json status.json --markdown status.md
```
Read-only by default. Set GH_TOKEN securely if authentication is needed. Do not put credentials in code, arguments, reports or issues. The status is a timestamped observation, not a guarantee of current availability or visual quality. Jobs use the API's latest filter, and artifact names are not assumed to identify a particular attempt.

## Notifications
GitHub Settings > Notifications > System > Actions: enable On GitHub and Email; disable failure-only filtering to receive both successful and failed completions for runs you trigger.
Issue #2 is the single optional status inbox. Subscribe to it if desired.
In a trusted workflow, a separate reporting job can call status.py with --issue 2 --mention 18032010thanh-stack. This requires actions: read and issues: write on that job only. It posts one report per run/attempt, with links, and checks for an existing marker before posting. Do not run multiple simultaneous writers for the same run/attempt. Do not attach sensitive logs.
The reporting job should run with if: always() after its workload dependencies. A report written before the reporting job itself completes correctly shows the overall run as in progress. Native Actions notifications communicate the terminal conclusion.
This does not push into a dormant ChatGPT conversation. It does not implement per-job event notifications or automatic retries. Enable optional reports for a future workflow only after testing and approval; no production workflow integration is included in v1.

## Test
Workflow .github/workflows/render-control-test.yml runs only on render-control-v1 when its workflow file changes. It creates a tiny harmless text artifact and deliberately fails a second job (exit 42), then reads live API data and posts one report. Overall workflow failure is intentional; the reporting job must pass. No Blender, video or production changes.
