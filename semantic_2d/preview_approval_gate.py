"""Human approval gate. A native 9:16 low-resolution render is 405x720;
the review MP4 is padded to 560x720 without distorting the artwork.
No high-resolution production render before the user approves that video.
An approval receipt is created only after explicit user confirmation.
"""
import json, os, pathlib, re

def require_preview_approval(width, approval_path, timeline_frames, fps):
    if width <= 405:
        return
    if not approval_path:
        raise RuntimeError("HIGH_RES_BLOCKED: user must approve full 560x720 preview first")
    receipt = json.loads(pathlib.Path(approval_path).read_text())
    preview = receipt["preview"]
    revision = os.environ.get("GITHUB_SHA", "")
    if not (
        receipt.get("decision") == "USER_APPROVED_LOW_RES_PREVIEW"
        and isinstance(receipt.get("user_confirmation"), str)
        and receipt["user_confirmation"].strip()
        and re.fullmatch(r"[0-9a-f]{40}", revision)
        and preview.get("source_revision") == revision
        and re.fullmatch(r"[0-9a-f]{64}", preview.get("sha256", ""))
        and (preview.get("width"), preview.get("height")) == (560, 720)
        and (preview.get("timeline_frames"), preview.get("fps")) == (timeline_frames, fps)
    ):
        raise RuntimeError("HIGH_RES_BLOCKED: missing, invalid or different-source user approval receipt")
