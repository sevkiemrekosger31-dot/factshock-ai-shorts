"""Set a Shorts cover after YouTube has finished with the video. Only ever sets a cover, never uploads or edits a video.

A cover that arrives while YouTube is still working on a new Short is accepted, but the channel page
then keeps showing a frame of the video. So the cover is set again when the work is surely done.

    python cover_later.py          the video this run has just uploaded
    python cover_later.py again    older videos listed in covers_again.json, with the picture from their own run
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

FOLDER = Path('cover-output')
PAUSES = (300, 300)                      # seconds: five minutes after the upload, and once more after ten
LIST = Path('covers_again.json')


def client():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    login = Credentials(token=None, refresh_token=os.environ['YOUTUBE_REFRESH_TOKEN'].strip(), token_uri='https://oauth2.googleapis.com/token',
                        client_id=os.environ['YOUTUBE_CLIENT_ID'].strip(), client_secret=os.environ['YOUTUBE_CLIENT_SECRET'].strip(),
                        scopes=['https://www.googleapis.com/auth/youtube.upload'])
    login.refresh(Request())
    return build('youtube', 'v3', credentials=login, cache_discovery=False)


def put(youtube, video, picture):
    from googleapiclient.http import MediaFileUpload
    if not re.fullmatch(r'[A-Za-z0-9_-]{11}', video):
        raise ValueError('Unexpected YouTube ID')
    try:
        youtube.thumbnails().set(videoId=video, media_body=MediaFileUpload(str(picture), mimetype='image/jpeg')).execute(num_retries=2)
        note = 'accepted'
    except Exception as exc:
        note = 'refused_' + str(getattr(getattr(exc, 'resp', None), 'status', type(exc).__name__))
    print(('' if note == 'accepted' else '::warning::') + f'Late cover · {video} · {note}', flush=True)
    return note == 'accepted'


def fresh():
    """The picture that this run has already drawn for its own upload."""
    found = sorted(FOLDER.glob('*.jpg'))
    if not found:
        return print('No new cover in this run')
    good = False
    for pause in PAUSES:
        time.sleep(pause)
        good = put(client(), found[-1].stem, found[-1]) or good      # a new login each time: the old one may have run out
    if good:
        (FOLDER / 'accepted').touch()


def again():
    from short_cover import render
    youtube, bad = client(), 0
    for row in json.loads(LIST.read_text(encoding='utf-8')):
        folder = Path('again') / row['video']
        subprocess.run(['gh', 'run', 'download', str(row['run']), '--repo', os.environ['GITHUB_REPOSITORY'], '-n', row['artifact'], '-D', str(folder)], check=True)
        picture = folder / 'cover.jpg'
        if not picture.is_file():
            render('k', folder / 'short.mp4', json.loads((folder / 'episode.json').read_text(encoding='utf-8'))['title'], picture)
        bad += not put(youtube, row['video'], picture)
    if bad:
        raise SystemExit(f'{bad} covers were refused')


if __name__ == '__main__':
    again() if sys.argv[1:] == ['again'] else fresh()
