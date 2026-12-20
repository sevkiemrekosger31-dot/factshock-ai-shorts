"""Re-edit the first episode using its approved narration, NPS photos and diagrams."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from urllib.request import urlopen
from episodes import choose_fact, pilot, prepare
from generate_short import OUT, duration, load_history, make_video, quality_check, run
from captions import validate

SOURCE = Path('bell-material')
CLOSE = '1A2F76B0-155D-451F-67FF067DEDBA95A4'
FULL = '357E4998-155D-451F-673E9C6A041F71D2'


def photo(asset, fallback):
    dest = OUT / (asset + '.png')
    try:
        url = 'https://npgallery.nps.gov/GetAsset/' + asset + '/original.jpg'
        with urlopen(url, timeout=16) as resp:
            raw = resp.read(5_000_000)
        if not raw.startswith(b'\xff\xd8'):
            raise ValueError('Not a JPEG')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'pipe:0', '-frames:v', '1', str(dest)],
                       input=raw, check=True)
        print('NPS photograph:', asset, flush=True)
        return dest
    except (OSError, ValueError, subprocess.SubprocessError):
        print('Photo unavailable. Using approved bell detail.', flush=True)
        return fallback


def frame(second, name):
    target = OUT / (name + '.png')
    run(['ffmpeg', '-v', 'error', '-y', '-ss', str(second), '-i', str(SOURCE/'short.mp4'),
         '-vf', 'crop=1080:1280:0:0', '-frames:v', '1', str(target)])
    return target


def diagram(index):
    # Deliberately schematic crack profiles. Marks convey a process, not an exact scale.
    title, sub = {
        3: ('TOOL MARKS', 'INSIDE THE GAP'),
        4: ('40+', 'DRILL MARKS'),
        5: ('1846', 'BEFORE REPAIR'),
        6: ('THE REPAIR', 'WIDENING THE GAP'),
        8: ('SECOND CRACK', 'THE REPAIR FAILED'),
    }[index]
    points = [(548, 1460), (562, 1320), (516, 1170), (522, 1090), (485, 962), (514, 844), (477, 770)]
    if index == 8:
        points = [(x,936+(y-770)*.77) for x,y in points]
    path = 'M' + ' L'.join(f'{x} {y}' for x,y in points)
    circles = []
    for (x,y),(a,b) in zip(points, points[1:]):
        n = round((y-b)/16)
        for j in range(n):
            circles.append((x+(a-x)*j/n, y+(b-y)*j/n))
    body = '<path d="'+path+'" fill="none" stroke="#211b18" stroke-width="7"/>'
    if index in (3,4,6,8):
        for x,y in circles:
            body += f'<circle cx="{x}" cy="{y}" r="23" fill="#160f0a" stroke="#e4aa62" stroke-width="2"/>'
        body += '<path d="'+path+'" fill="none" stroke="#160f0a" stroke-width="35"/>'
    if index == 8:
        body += '<path d="M477 940 L512 853 501 811 526 784 513 742 523 699 496 642 510 583" stroke="#ffedb0" stroke-width="8" fill="none"/>'
    cx,cy = (515,759) if index==8 else (520,1095)
    if index in (3,8):
        body += f'<circle cx="{cx}" cy="{cy}" r="83" stroke="#fff3c2" stroke-width="4" fill="none"/><path d="M{cx+77} {cy-32} l85 -58 h105" stroke="#fff3c2" stroke-width="3" fill="none"/><circle cx="{cx+267}" cy="{cy-90}" r="7" fill="#fff3c2"/>'
    if index == 4:
        body = f'''<g clip-path="url(#lens)"><rect x="160" y="520" width="760" height="820" fill="url(#metal)"/>
            <g transform="translate(540 947) scale(6.4) translate(-516 -1090)">{body}</g></g>
            <circle cx="540" cy="947" r="351" fill="none" stroke="#081923" stroke-width="30"/>
            <circle cx="540" cy="947" r="357" fill="none" stroke="#fbd28a" stroke-width="6"/>
            <path d="M698 955 L774 910" fill="none" stroke="#ffe4ab" stroke-width="5"/>
            <circle cx="698" cy="955" r="11" fill="#ffe4ab"/>'''
    if index == 6:
        body = f'''<rect x="50" y="585" width="980" height="735" rx="30" fill="#0a1f2b" stroke="#59717c" stroke-width="3"/>
            <g font-size="38" font-family="DejaVu Sans" font-weight="bold" fill="#ffe0a2" text-anchor="middle">
            <text x="283" y="680">BEFORE</text><text x="797" y="680">AFTER</text></g>
            <rect x="90" y="730" width="386" height="540" fill="url(#metal)" rx="15"/>
            <rect x="604" y="730" width="386" height="540" fill="url(#metal)" rx="15"/>
            <g transform="translate(-105 165) scale(.75)"><path d="{path}" fill="none" stroke="#20140e" stroke-width="10"/></g>
            <g transform="translate(409 165) scale(.75)">{body}</g>
            <path d="M500 1002H573 M544 972L574 1002L544 1032" fill="none" stroke="#ffe0a2" stroke-width="11"/>'''
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1920" viewBox="0 0 1080 1920">
    <defs>
    <clipPath id="lens"><circle cx="540" cy="947" r="350"/></clipPath>
    <linearGradient id="metal"><stop stop-color="#482819"/><stop offset=".28" stop-color="#d5a25f"/><stop offset=".48" stop-color="#97643b"/><stop offset=".94" stop-color="#38241d"/></linearGradient>
    <pattern id="grid" width="66" height="66" patternUnits="userSpaceOnUse"><path d="M66 0H0V66" stroke="#25404b" stroke-width="2" fill="none"/></pattern>
    </defs>
    <rect width="1080" height="1920" fill="#081923"/><rect width="1080" height="1920" fill="url(#grid)"/>
    <g font-family="DejaVu Sans" text-anchor="middle" font-weight="bold">
    <text x="540" y="244" font-size="29" fill="#e8b774" letter-spacing="6">LIBERTY BELL • DETAIL</text>
    <text x="540" y="397" font-size="{146 if index in (4,5) else 84}" fill="#fff8ee">{title}</text>
    <text x="540" y="465" fill="#c9d9dd" font-size="33" letter-spacing="4">{sub}</text>
    </g>
    <path d="M260 558Q540 512 820 558 Q840 1110 1050 1440 Q540 1590 30 1440 Q240 1110 260 558Z" fill="url(#metal)" stroke="#efbc71" stroke-width="4"/>
    <g stroke="#efd398" stroke-width="7" fill="none" opacity=".6"><path d="M258 590 Q540 650 822 590 M257 616 Q540 676 823 616 M125 1250Q540 1370 955 1250 M109 1282Q540 1402 971 1282"/></g>
    {body}
    <text x="540" y="1665" font-size="27" fill="#93b6c2" text-anchor="middle" letter-spacing="5" font-family="DejaVu Sans">ILLUSTRATION</text></svg>"""
    source = OUT/f'schematic_{index}.svg'
    source.write_text(svg)
    target = OUT/f'schematic_{index}.png'
    run(['ffmpeg','-v','error','-y','-i',str(source),'-frames:v','1',str(target)])
    return target


def main():
    for name, sha in [('short.mp4','6b5b8a3e3f6198eea82b22fb2f4bd71638a814ad7f6c534eefdb2f81d7234e5c'),
                      ('voice.mp3','3ff1d1e97c2886f013de199d0a3b95935a66aef84ebbb228d8566eae14072e1c')]:
        if hashlib.sha256((SOURCE/name).read_bytes()).hexdigest() != sha:
            raise RuntimeError('Unexpected source material')
    history = load_history()
    fact = choose_fact(history)
    assert fact['id'] == 'liberty-repair' and fact['id'] not in history
    OUT.mkdir(exist_ok=True)
    item = prepare(pilot(), fact)
    assert item['script'] == (SOURCE/'script.txt').read_text()
    for name in ('voice.mp3', 'script.txt', 'caption_qc.json', 'subtitles.ass'):
        shutil.copyfile(SOURCE/name, OUT/name)
    # Let muted viewers see the complete question from frame one.
    ass = OUT/'subtitles.ass'
    lines = ass.read_text().splitlines()
    first = next(i for i,line in enumerate(lines) if line.startswith('Dialogue:'))
    a,b = (line.split(',',9) for line in lines[first:first+2])
    a[2] = b[2]
    a[-1] += ' ' + b[-1]
    lines[first:first+2] = [','.join(a)]
    ass.write_text('\n'.join(lines)+'\n')
    qc = json.loads((OUT/'caption_qc.json').read_text())
    qc['groups'] = sum(line.startswith('Dialogue:') for line in lines)
    (OUT/'caption_qc.json').write_text(json.dumps(qc,indent=2))
    validate(OUT/'subtitles.ass', item['script'])
    # Only reviewed frames from the bell exterior and the clapper.
    macro = frame(.32, 'gap')
    wide = frame(3.5, 'museum')
    clapper = frame(20.4, 'clapper')
    close_photo, full_photo = photo(CLOSE, macro), photo(FULL, wide)
    stills = [macro, full_photo, close_photo, diagram(4), diagram(5),
              diagram(6), clapper, diagram(8), full_photo]
    if close_photo == macro:
        stills[2] = diagram(3)
    for i, pic in enumerate(stills, 1):
        shutil.copyfile(pic, OUT/f'scene_{i:02}.png')
        scene = item['scenes'][i-1]
        scene['visual'] = pic.name
        if pic.name.startswith('schematic'):
            scene['motion'] = 'plate'
    item['visual_prompts'] = [p.name for p in stills]
    item['scenes'][1]['motion'] = 'push'
    item['scenes'][2]['motion'] = 'detail' if close_photo != macro else 'plate'
    item['scenes'][8]['motion'] = 'pull'
    length = duration(OUT/'voice.mp3')
    cuts = [0, 2.25, 5.75, 8.27, 11.1, 15.6, 19.6, 22.55, 26.95, length]
    item['scene_lengths'] = [b-a for a,b in zip(cuts,cuts[1:])]
    item['shot_plan'] = [p.name for p in stills]
    images = {'reviewed':True, 'approved_scenes':list(range(1,10)),
              'edit_map':{i:i for i in range(1,10)}, 'distinct':len(set(stills)),
              'estimated_images_usd':0, 'shots':item['shot_plan']}
    meta = json.loads((SOURCE/'youtube_metadata.json').read_text())
    if full_photo != wide or close_photo != macro:
        meta['description'] += '\nPhotos courtesy of the National Park Service.'
    meta['description'] += '\nIncludes illustrative reconstructions and diagrams.'
    for key, data in [('image_report',images),('scene_plan',item),('fact_check',fact),
                      ('youtube_metadata',meta),('next_fact_history',(history+[fact['id']])[-200:])]:
        (OUT/f'{key}.json').write_text(json.dumps(data,indent=2))
    make_video(length,item)
    quality_check(duration(OUT/'short.mp4'))


if __name__ == '__main__':
    main()
