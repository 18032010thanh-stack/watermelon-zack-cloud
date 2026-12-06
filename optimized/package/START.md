# ZACK BLENDER OPTIMIZED — V1.0-rc1

Status: release candidate. The package is not an approved general-purpose video generator. Read SKILL.md once, then only the sections needed for the task. No dependency on the old ZIP. Original scripts, ready-made rigs and reference images are expanded under engine/. The external assets and Blender binary are acquired as needed. No local rendering.

1. Run `python tests/check_package.py` after extraction.
2. Upload the extracted repository structure including .github to an authorized GitHub repository (not an unrelated main branch).
3. Use `.github/workflows/production.yml` for baseline, voice, preview and final stages. Read the commands in SKILL.md. New stories use projects/<slug>/ and need a story-specific bake.py. Do not invoke the original onion director for a new story.
4. Review actual preview frames and continuous-motion samples. Repair failures before approving the exact preview revision. No automatic visual approval.
5. Only then run final. Check assembled MP4, audio and captions.

Do not read archived example workflows as instructions. They include historical run IDs and are not installed as active workflows. See AUDIT.md for measured evidence, limitations and provenance. User preferences: cloud-only, reuse-first, do everything possible in the current task, concise status plus current episode; provide actual images/video even if unreviewed; do not require Gemini or encrypted source.
