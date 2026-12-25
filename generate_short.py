import requests
import base64
import json
import math
import os
import re
import subprocess
import shutil
from pathlib import Path
from fish_retry import request_voice

from openai import OpenAI, BadRequestError

from captions import validate, write_captions
from episodes import FEATURES, SCENES, choose_fact, feature, pilot, prepare, prompt
from soundtrack import score
from visual_check import review, edit_map

OUT = Path('output')
HISTORY = Path('fact_history.json')
MODEL = os.getenv('OPENAI_MODEL', 'gpt-4.1-mini')
IMAGE_MODEL = os.getenv('IMAGE_MODEL', 'gpt-image-2.6-flare')
FISH_MODEL = os.getenv('FISH_MODEL', 's3-pro-free')
FPS = 25
# Target for images per episode. Actual billing can differ.
IMAGE_ALLOWANCE = .135
CLIENT = None


def run(args):
    subprocess.run(args, check=True)


def duration(path):
    return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=noprint_wrappers=1:nokey=1',str(path)],text=True).strip())


def load_history():
    try:
        data=json.loads(HISTORY.read_text(encoding='utf-8')) if HISTORY.exists() else []
        if isinstance(data, dict):
            data = data.get('used_topics', data.get('history', data.get('used', [])))
        if not isinstance(data, list):
            raise ValueError('Unexpected history format')
        return [str(x.get('id', x.get('topic', ''))) if isinstance(x, dict) else str(x) for x in data]
    except (ValueError,OSError) as exc:
        if HISTORY.exists():
            raise RuntimeError('History unreadable; refusing to reset and repeat topics') from exc
        return []


def voice(item):
    if FISH_MODEL != 's3-pro-free':
        raise RuntimeError('Paid model disabled in this configuration')
    # Same voice, speed and two cues. Stress the event and its decisive change.
    lead = item['scenes'][0]['narration']
    cues = {0: '[curious] ' if lead.endswith('?') else '[emphasis] ',
            4: '[emphasis] '}
    spoken = ' '.join(cues.get(i, '') + s['narration'] for i,s in enumerate(item['scenes']))
    response = request_voice('https://api.fish.audio/v1/tts',
        plain_text=item['script'],
        headers={'Authorization': 'Bearer ' + os.environ['FISH_API_KEY'], 'Content-Type': 'application/json', 'model': FISH_MODEL},
        json={'text': spoken, 'reference_id': os.environ['FISH_VOICE_ID'], 'format': 'mp3',
              'mp3_bitrate': 192, 'normalize': True, 'prosody': {'speed': .95, 'volume': 0}},
        timeout=120)
    (OUT/'voice.mp3').write_bytes(response.content)
    return duration(OUT/'voice.mp3')


def generate_story_and_voice(fact, revisit=False):
    revision = ''
    target = 75
    narrations = 0
    for attempt in range(6):
        try:
            if fact['id'] in FEATURES and not revisit and not attempt:
                data = feature(fact['id'])
            elif fact['id'] == 'yosemite-firefall' and not revisit and not attempt:
                from firefall import yosemite
                data = yosemite()
            elif fact['id'] == 'liberty-repair' and not revisit and not attempt:
                data = pilot()
            else:
                result = CLIENT.responses.create(
                    model=MODEL, input=prompt(fact, target, revision, revisit),
                    text={'format': {'type': 'json_object'}}, max_output_tokens=2200)
                data = json.loads(result.output_text)
            item = prepare(data, fact, revisit)
        except (ValueError, IndexError, KeyError, TypeError, AttributeError) as exc:
            revision = f'Correct formatting: {str(exc)[:140]}'
            print(revision, flush=True)
            continue
        length = voice(item)
        narrations += 1
        print(f'Single take {narrations}: {length:.2f}s', flush=True)
        if 30.1 <= length <= 39.85:
            return item, length
        if length < 1 or narrations >= 3:
            break
        # Rewrite for the real speaker. Never time-stretch speech or cut a sentence.
        words = len(item['script'].split())
        target = min(96, max(56, round(words*35/length)))
        revision = (f'Last {words} words took {length:.1f} seconds. '
                    f'Rewrite to {target} words including the opening. Keep nine beats.')
    raise RuntimeError('No valid 30–40 second take. Stopped before image generation.')


def make_captions(item, length):
    with (OUT/'voice.mp3').open('rb') as f:
        transcript = CLIENT.audio.transcriptions.create(
            model='whisper-1', language='en', file=f, response_format='verbose_json',
            timestamp_granularities=['word'])
    write_captions(OUT, item, transcript.words or [], length)


def make_images(prompts, fact):
    spend = 0.
    calls = 0
    report = []
    # Three comparison cuts and a diagram are animated locally.
    first = fact['id'] == 'liberty-repair'
    order = [1, 2, 3, 6, 7, 5, 8, 4, 9] if first else [1, 2, 4, 6, 8, 5, 7, 3, 9]
    subject = ("Philadelphia Liberty Bell, USA. Plain historic American bronze bell, flared rim, "
               "two narrow horizontal bands, dark timber yoke. Keep surfaces plain without figure reliefs. "
               if first else f"Episode context only: {fact['fact'][:220]}. ")
    style = ('Vertical documentary still. Show the event in progress, striking silhouette, '
             'crisp texture, natural side light. One composition, main clue centered '
             'in middle 65 percent. No panels, labels, captions, logos, borders or maps. '
             'Peaceful, non-graphic, accurate. ')
    if fact['id']=='bridge-stripes':
        subject = 'Golden Gate Bridge. The real bridge is International Orange. Stripes only on an unbuilt proposal model if specifically requested. '
    if fact['id']=='yosemite-firefall':
        subject = 'Real California mountain landscape, Yosemite National Park in winter. Any orange is backlit WATER only, never lava, no actual fire, no volcano. '
    available = []
    for index in order:
        forecast = max([r['estimate_usd'] for r in report] or [.015])
        if len(available) >= 5 or (calls and spend + forecast > IMAGE_ALLOWANCE):
            break
        try:
            calls += 1
            result = CLIENT.images.generate(model=IMAGE_MODEL, prompt=style + subject + 'This shot: ' + prompts[index-1][:440],
                                            size='1024x1536', quality='low', n=1)
        except BadRequestError as exc:
            body = getattr(exc, 'body', None) or {}
            error = body.get('error', body) if isinstance(body, dict) else {}
            if (error or {}).get('code') != 'moderation_blocked' and getattr(exc,'code',None) != 'moderation_blocked':
                raise
            print(f'Image {index} unavailable. Will use an approved shot from this episode.', flush=True)
            continue
        encoded = result.data[0].b64_json
        if not encoded:
            raise RuntimeError('Image API returned no data')
        (OUT / f'scene_{index:02}.png').write_bytes(base64.b64decode(encoded, validate=True))
        usage = getattr(result, 'usage', None)
        generated = getattr(usage, 'output_tokens', None)
        inputs = getattr(usage, 'input_tokens', None)
        cost = (30 * (generated or 825) + 5 * (inputs or 200)) / 1_000_000
        spend += cost
        available.append(index)
        report.append({'scene': index, 'estimate_usd': cost, 'output_tokens': generated, 'input_tokens': inputs})
        print(f'Image {index} ready. Estimated image spend USD {spend:.4f}', flush=True)
    if len(available) < 3:
        raise RuntimeError('Insufficient distinct approved images for this episode')
    accepted, reasons = review(CLIENT, MODEL, OUT, available, prompts, fact)
    chosen = edit_map(accepted, SCENES, first)
    for index in range(1, SCENES+1):
        if index in accepted:
            continue
        nearest = chosen[index]
        shutil.copyfile(OUT / f'scene_{nearest:02}.png', OUT / f'scene_{index:02}.png')
        report.append({'scene': index, 'source_scene': nearest})
    summary = {'model': IMAGE_MODEL, 'calls': calls, 'distinct': len(accepted), 'reviewed': True,
               'approved_scenes': accepted, 'edit_map': chosen, 'review_notes': reasons,
               'estimated_images_usd': round(spend, 5), 'shots': report}
    (OUT/'image_report.json').write_text(json.dumps(summary, indent=2))
    return summary


def make_video(audio_length,item):
    elapsed=0.
    events=[]
    ends=[]
    for scene,length in zip(item['scenes'],item['scene_lengths']):
        if not math.isfinite(length) or length<=0: raise ValueError('Invalid shot duration')
        events.append((elapsed,scene['effect']))
        elapsed+=length
        ends.append(round(elapsed*FPS))
    if len(ends)!=9 or abs(elapsed-audio_length)>.12: raise ValueError('Invalid cut list')
    ends[-1]=math.ceil(audio_length*FPS)
    images=json.loads((OUT/'image_report.json').read_text())
    sources=[images['edit_map'][str(n)] for n in range(1,10)]
    if not set(sources)<=set(images['approved_scenes']): raise ValueError('Unreviewed image')
    plan=dict(topic=item['topic_id'],ends=ends,sources=sources,fps=FPS,action=item.get('action'),
              plates=[scene.get('motion')=='plate' for scene in item['scenes']],
              archival=bool(item.get('shot_plan')))
    (OUT/'motion.json').write_text(json.dumps(plan,indent=2))
    score(OUT/'score.wav', audio_length, item, events)
    filters = ('[0:v]ass=output/subtitles.ass[v];'
               '[1:a]highpass=f=65,loudnorm=I=-16:TP=-2:LRA=9,aresample=48000,asplit=2[read][key];'
               '[2:a]aresample=48000[bed];'
               '[bed][key]sidechaincompress=threshold=0.07:ratio=3:attack=15:release=260[ducked];'
               '[read][ducked]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.92:level=0[a]')
    command=['ffmpeg','-v','error','-y','-nostdin','-f','rawvideo','-pix_fmt','rgba',
             '-s','1080x1920','-r',str(FPS),'-i','pipe:0','-i',str(OUT/'voice.mp3'),
             '-i',str(OUT/'score.wav'),'-filter_complex',filters,'-map','[v]','-map','[a]',
             '-pix_fmt','yuv420p','-c:v','libx264','-threads','4','-preset','veryfast','-crf','18',
             '-c:a','aac','-b:a','160k','-t',f'{audio_length:.3f}','-movflags','+faststart',str(OUT/'short.mp4')]
    with subprocess.Popen(['node','motion.cjs'],stdout=subprocess.PIPE) as video:
        try:
            subprocess.run(command,stdin=video.stdout,check=True)
        finally:
            video.stdout.close()
        if video.wait(): raise RuntimeError('Frame generation failed')
    n=int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
            '-show_entries','stream=nb_frames','-of','csv=p=0',str(OUT/'short.mp4')]))
    if abs(n-ends[-1])>1: raise RuntimeError('Incomplete visual sequence')


def quality_check(final_length):
    # Hard-fail objective checks.
    if not 30 <= final_length <= 40:
        raise RuntimeError(f'Video length invalid: {final_length:.2f}')
    probe = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-of', 'json',
        str(OUT/'short.mp4')], text=True))
    video = next((x for x in probe['streams'] if x['codec_type'] == 'video'), None)
    audio = next((x for x in probe['streams'] if x['codec_type'] == 'audio'), None)
    if not video or (video['width'], video['height']) != (1080, 1920):
        raise RuntimeError('Invalid Shorts video resolution')
    if not audio:
        raise RuntimeError('Missing audio track')
    if (OUT/'short.mp4').stat().st_size < 100_000:
        raise RuntimeError('Video file unexpectedly small')
    if abs(float(video['duration']) - float(audio['duration'])) > .15:
        raise RuntimeError('Audio and video lengths differ')
    validate(OUT/'subtitles.ass', (OUT/'script.txt').read_text(encoding='utf-8'))
    qc = {'passed': True, 'duration_seconds': round(final_length, 2),
          'resolution': '1080x1920', 'audio_present': True, 'script_complete': True,
          'visual_review_required': True}
    (OUT/'quality_report.json').write_text(json.dumps(qc, indent=2), encoding='utf-8')


def main():
    global CLIENT
    CLIENT = OpenAI(api_key=os.environ['OPENAI_API_KEY'], timeout=180, max_retries=1)
    OUT.mkdir(exist_ok=True)
    history = load_history()
    fact = choose_fact(history)
    print('Selected:', fact['id'], flush=True)
    item, audio_length = generate_story_and_voice(fact, fact['id'] in history)
    (OUT/'script.txt').write_text(item['script'],encoding='utf-8')
    (OUT/'fact_check.json').write_text(json.dumps(fact,indent=2,ensure_ascii=False),encoding='utf-8')
    tags=[x for x in item['hashtags'] if isinstance(x,str) and x.startswith('#')][:5]
    clean=lambda value: re.sub(r'[<>]', '', str(value)).strip()
    meta = {
        'title': clean(item['title'])[:95],
        'description': clean(item['description']) + '\n\n' + ' '.join(tags) + '\n\nIncludes AI illustrations and motion graphics.\nSource: ' + fact['source'],
        'tags': ['FactShock AI', 'Science Facts', fact['category'], fact['id'].replace('-', ' ')] +
                [tag[1:] for tag in tags],
    }
    (OUT/'youtube_metadata.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding='utf-8')
    make_captions(item, audio_length)
    make_images(item['visual_prompts'], fact)
    (OUT/'scene_plan.json').write_text(json.dumps(item,indent=2),encoding='utf-8')
    make_video(audio_length,item)
    final_length=duration(OUT/'short.mp4')
    quality_check(final_length)

    # History is committed only after a successful upload, in the workflow.
    history.append(fact['id'])
    history = history[-200:]
    (OUT/'next_fact_history.json').write_text(json.dumps(history,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    print(f'FACTSHOCK VIDEO READY: {final_length:.2f}s',flush=True)

if __name__=='__main__':
    main()
