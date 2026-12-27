"""Optional after-delivery step. Can set a thumbnail, never insert or edit a video."""
import os
from pathlib import Path
import re
import shutil
import time

POSTER = Path("output/cover.jpg")


def render(profile, movie, title, dest):
    """The poster was designed and drawn together with the video. Only copy it."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(POSTER, dest)
    # 2 MB is the limit YouTube documents for thumbnails.
    if not 4 <= dest.stat().st_size < 2_000_000 or dest.read_bytes()[:3] != b'\xff\xd8\xff':
        raise ValueError("Unexpected cover payload")


def processing_reader(credentials):
    """For upload-only clients, use read-only access only if already granted."""
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    reader = Credentials(token=None, refresh_token=credentials.refresh_token,
                         client_id=credentials.client_id, client_secret=credentials.client_secret,
                         token_uri=credentials.token_uri,
                         scopes=["https://www.googleapis.com/auth/youtube.readonly"])
    reader.refresh(Request())
    return build("youtube", "v3", credentials=reader, cache_discovery=False)


def wait_for_processing(reader, video_id):
    for pause in (0, 4, 8, 12, 18, 24):
        if pause:
            time.sleep(pause)
        response = reader.videos().list(
            part="processingDetails", id=video_id,
            fields="items(id,processingDetails(processingStatus))").execute(num_retries=0)
        rows = response.get("items", [])
        if not rows:
            continue
        if len(rows) != 1 or rows[0].get("id") != video_id:
            return "id_mismatch"
        status = rows[0].get("processingDetails", {}).get("processingStatus")
        if status == "succeeded":
            return "ready"
        if status and status != "processing":
            return "processing_failed"
    return "processing_timeout"


def attach(service, profile, video_id, movie, title, *, upload_credentials=None):
    """Never propagate thumbnail or reporting errors to the publication ledger."""
    stage = "render"
    try:
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            raise ValueError("Unexpected YouTube ID")
        dest = Path("cover-output") / (video_id + ".jpg")
        render(profile, movie, title, dest)
        stage = "processing_check"
        # Isolate read access from the uploader so a missing grant cannot block delivery.
        reader = service
        if upload_credentials is not None:
            scopes = upload_credentials.granted_scopes or upload_credentials.scopes or []
            if not any(s.rsplit("/", 1)[-1] in ("youtube", "youtube.readonly", "youtube.force-ssl")
                       for s in scopes):
                try:
                    reader = processing_reader(upload_credentials)
                except Exception:
                    reader = None                    # upload-only login: it may not look, but it may set a cover
        status = wait_for_processing(reader, video_id) if reader is not None else "ready"
        if status == "ready":
            stage = "thumbnail_set"
            from googleapiclient.http import MediaFileUpload
            pauses = (0,) if reader is not None else (20, 40, 60)       # without a look, give YouTube time instead
            for n, pause in enumerate(pauses, 1):
                if pause:
                    time.sleep(pause)
                try:
                    result = service.thumbnails().set(
                        videoId=video_id, media_body=MediaFileUpload(str(dest), mimetype="image/jpeg",
                                                                   resumable=False)).execute(num_retries=0)
                    break
                except Exception as exc:
                    refused = getattr(getattr(exc, "resp", None), "status", None) == 403     # the channel is not verified by phone
                    if refused or n == len(pauses):
                        raise
            status = "accepted" if result.get("items") else "unconfirmed"
    except Exception as exc:
        http_code = getattr(getattr(exc, "resp", None), "status", None)
        status = stage + "_" + (str(http_code) if isinstance(http_code, int) else type(exc).__name__)
    try:
        line = f"Shorts cover · {profile} · {video_id} · {status}"
        if status == "accepted" and dest.is_file():
            (dest.parent / 'accepted').touch()
        if status != "accepted":
            line += " · Check the existing video in Studio. Do not upload it again."
        print(("" if status == "accepted" else "::warning::") + line, flush=True)
        if os.getenv("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
                print("\n" + line, file=out)
    except OSError:
        pass
    return status
