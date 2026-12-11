# GitHub Render Control V10 | Codex operations

This is the current operational handoff, not a development report. Read `AGENTS.md` once. Use the pinned implementation and the current video task; do not read older render-control reports, recreate V1-V10, or run old audits.

1. `python VERIFY_SOURCE.py` verifies the five embedded original Git blobs. No network is needed for this check.
2. Use `runtime/setup-blender.sh` and the existing current-project renderer on GitHub Linux x64. `runtime/STEPS.yml` is a non-triggering integration example. Never run `vendor/rc1-ep02/setup.sh` itself: it is retained only to verify the source of the runtime adapter.
3. Use the four embedded monitoring, artifact, notification and recovery scripts as directed in `AGENTS.md`. Optional profiling/advanced tools are locked in `SOURCE_LOCK.json`; recover only the required group using `VERIFY_SOURCE.py`.
4. Do not start any render without a current authorized video or animation task. No old episode, old request, old audit or infrastructure research is authorized by this package.

The package contains the original core code and a minimal runtime adapter. It is not a full offline copy of all advanced modules or a self-contained scene renderer. The current project supplies its own scene, assets, bake and author engine.
