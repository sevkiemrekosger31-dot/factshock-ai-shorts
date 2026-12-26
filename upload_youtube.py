
import os
from release_clock import delivery, verified
import json
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

OUT = Path("output")
VIDEO = OUT / "short.mp4"
METADATA = OUT / "youtube_metadata.json"

if not VIDEO.is_file() or VIDEO.stat().st_size == 0:
    raise FileNotFoundError("Video missing or empty")

if not METADATA.is_file():
    raise FileNotFoundError("YouTube metadata missing")

data = json.loads(METADATA.read_text(encoding="utf-8"))

title = str(data["title"]).strip()[:100]
description = data.get("description")
if not title or not isinstance(description, str) or not description.strip() or len(description.encode()) > 5000:
    raise ValueError("Invalid video title or description")

from episodes import youtube_description
item = json.loads((OUT / "scene_plan.json").read_text(encoding="utf-8"))
fact = json.loads((OUT / "fact_check.json").read_text(encoding="utf-8"))
if (item["script"] != (OUT / "script.txt").read_text(encoding="utf-8")
        or title != item["title"].replace("<", "").replace(">", "").strip()[:95]
        or description != youtube_description(item, fact)):
    raise ValueError("Upload details do not match the narrated fact")

credentials = Credentials(
    token=None,
    refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
    token_uri="https://oauth2.googleapis.com/token",
    client_id=os.environ["YOUTUBE_CLIENT_ID"],
    client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
    scopes=["https://www.googleapis.com/auth/youtube.upload"],
)

credentials.refresh(Request())

youtube = build(
    "youtube",
    "v3",
    credentials=credentials,
    cache_discovery=False
)

privacy = os.getenv("YOUTUBE_PRIVACY", "private").lower()

if privacy not in ("private", "unlisted", "public"):
    raise ValueError("Invalid privacy setting")

# Older queued workflows also check out the latest main. Recover their slot
# from the reservation instead of treating an expired run as a manual upload.
slot = os.getenv("PLANNED_RELEASE", "")
if privacy == "public" and os.getenv("GITHUB_ACTIONS") == "true":
    from publication import read_ledger
    reserved = read_ledger().get(os.environ["GITHUB_RUN_ID"], {})
    if reserved.get("status") != "pending" or (slot and slot != reserved["slot"]):
        raise RuntimeError("Missing or mismatched upload reservation")
    slot = reserved["slot"]
    if not slot.startswith("manual-"):
        os.environ["PLANNED_RELEASE"] = slot

print("Uploading FactShock AI video...", flush=True)
plan = delivery(privacy)
request = youtube.videos().insert(
    part="snippet,status",
    body={
        "snippet": {
            "title": title,
            "description": description,
            "categoryId": "28",
            "defaultLanguage": "en",
            "defaultAudioLanguage": "en-US",
            "tags": data.get("tags") or ["FactShock", "Science Facts", "YouTube Shorts"]
        },
        "status": {
            **plan,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": True
        }
    },
    media_body=MediaFileUpload(
        str(VIDEO),
        mimetype="video/mp4",
        resumable=True,
        chunksize=5 * 1024 * 1024
    )
)

response = None

while response is None:
    status, response = request.next_chunk(num_retries=3)

    if status:
        print(
            f"Upload progress: {status.progress() * 100:.0f}%",
            flush=True
        )

video_id = response["id"]
(OUT / "uploaded_id.txt").write_text(video_id, encoding="utf-8")

actual = response.get("status", {})
receipt = dict(video_id=video_id, privacy=actual.get("privacyStatus"),
               publish_at=actual.get("publishAt"), slot=slot, verified=verified(plan, actual))
receipt["description_confirmed"] = ' '.join(str((response.get('snippet') or {}).get('description') or '').split()) == ' '.join(description.split())
(OUT / "delivery.json").write_text(json.dumps(receipt), encoding="utf-8")
if not receipt["description_confirmed"]:
    print('::warning::YouTube did not confirm this description. Check the existing upload in Studio. Do not upload again.')
if not receipt["verified"]:
    raise RuntimeError("Unexpected visibility or schedule. Inspect existing receipt before retrying.")
print("Verified YouTube delivery", receipt, flush=True)
if privacy == "public":
    from short_cover import attach
    attach(youtube, 'f', video_id, VIDEO, title, upload_credentials=credentials)
print("Video ID:", video_id, flush=True)
print("Title:", title, flush=True)
print("Privacy:", actual.get("privacyStatus"), flush=True)
