"""Keep script typography and use speech recognition solely for time anchors."""
import json
import math
import re
import unicodedata
from difflib import SequenceMatcher

def ass_time(value):
    ticks=max(0,round(float(value)*100))
    h,r=divmod(ticks,360000)
    m,r=divmod(r,6000)
    s,cs=divmod(r,100)
    return f'{h}:{m:02}:{s:02}.{cs:02}'


def caption_groups(words):
    """Choose readable lines without changing any spoken-word timestamps."""
    words = list(words)
    count = len(words)
    # Score complete sequences backwards. Filling each line greedily can leave
    # a noun on its own ("it onto the" / "bridge.") or split a proper name.
    costs = [math.inf] * count + [0]
    cuts = [count] * count
    connectors = set('a an the this that these those my your our their to of in and or against from at'.split())
    for start in reversed(range(count)):
        for end in range(start + 1, min(count, start + 4) + 1):
            n = end - start
            text = ' '.join(w[2] for w in words[start:end])
            duration = words[end-1][1] - words[start][0]
            if n > 1:
                previous = words[end-2]
                if (re.search(r'[.!?;:]$', previous[2]) or words[end-1][0] - previous[1] > .38
                        or len(text) > (18 if n == 4 else 21) or duration > 2.1):
                    break
            # Prefer two or three words with at least half a second to read.
            last = words[end-1][2]
            cost = costs[end] + 1
            if n == 1:
                cost += 5
            if duration < .5:
                cost += 3
            if len(text) > 18:
                cost += .4
            if ',' in text[:-1]:
                cost += 2
            if last.lower() in connectors:
                cost += 2
            if end < count and last.istitle() and last[-1].isalpha() and words[end][2].istitle():
                cost += 4
            if cost <= costs[start]:
                costs[start], cuts[start] = cost, end
    groups = []
    i = 0
    while i < count:
        groups.append(words[i:cuts[i]])
        i = cuts[i]
    return groups



def norm(token):
    return re.sub('[^a-z0-9]', '', unicodedata.normalize('NFKD', token.casefold()))


# Anchor the turning point in the drawing to the voice. Each value refers
# to the matching stage of the illustration, not a fixed number of seconds.
CUE_WORDS = {
    'cold-can': ('form', .49),
    'loose-laces': ('pull', .65),
    'cool-spoon': ('faster', .54),
    'bent-straw': ('bends', .46),
    'spinning-egg': ('keeps', .42),
    'drinking-straw': ('pushes', .48),
    'microwave-plate': ('through', .53),
    'snack-flight': ('expands', .5),
    'mirror-distance': ('moves', .49),
    'touch-grid': ('changes', .44),
    'quarter-edge': ('sandwich', .45),
    'lcd-shades': ('blocks', .52),
    'soda-bubbles': ('pressure', .32), 'goosebumps': ('up', .8),
    'cuttlefish-colors': ('shrink', .57), 'marble-line': ('resumed', .26),
    'sailing-rocks': ('against', .38), 'titan-rain': ('rain', .5),
}


def mark_action(item, words):
    item.pop('action', None)
    cue = CUE_WORDS.get(item.get('topic_id'))
    if not cue or len(item['scenes']) != 9:
        return
    i = sum(len(row['narration'].split()) for row in item['scenes'][:4])
    group = words[i:i+len(item['scenes'][4]['narration'].split())]
    if not group or group[-1][1] <= group[0][0]:
        return
    for start, _, word in group:
        if norm(word) == cue[0]:
            when = (start-group[0][0]) / (group[-1][1]-group[0][0])
            if .12 < when < .88:
                item['action'] = dict(word=cue[0], when=when, phase=cue[1])
            break


def align(item, raw, duration):
    tokens = item['script'].split()
    if any(not norm(t) or re.search(r'[{}\\]', t) for t in tokens):
        raise ValueError('Invalid script token')
    starts, ends, heard = [], [], []
    for row in raw:
        get = row.get if isinstance(row, dict) else lambda k: getattr(row, k)
        start, end, word = float(get('start')), float(get('end')), norm(get('word'))
        if word and math.isfinite(start) and math.isfinite(end) and 0 <= start < end <= duration + 0.3:
            starts.append(start)
            ends.append(min(duration, end))
            heard.append(word)
    matcher = SequenceMatcher(None, [norm(t) for t in tokens], heard, autojunk=False)
    anchors = []
    for i, j, size in matcher.get_matching_blocks():
        for k in range(size):
            s, e = starts[j+k], ends[j+k]
            if e - s > 1.75 or e <= s or (anchors and s < anchors[-1][2] - .02):
                continue
            anchors.append((i+k, max(anchors[-1][2] if anchors else 0, s), e))
    if len(anchors) < .68 * max(len(tokens), len(heard)):
        raise RuntimeError('Voice and script disagree, insufficient matching words')
    # Interpolate gaps in the speech timeline. A zero-width ASR gap borrows
    # time from its neighbors instead of dropping words with identical starts.
    bounds = {0: 0., len(tokens): duration}
    for i, start, end in anchors:
        if i:
            bounds[i] = start
    times = [0.] * (len(tokens)+1)
    fixed = sorted(bounds)
    for left, right in zip(fixed, fixed[1:]):
        region = tokens[left:right]
        weights = [max(3, min(len(norm(t)), 9)) for t in region]
        if len(region) > 1:
            # Reject long stretches with no trustworthy speech anchors.
            gap = bounds[right] - bounds[left]
            if gap > max(3.8, len(region) * 1.1) or len(region) > 13:
                raise RuntimeError('Unreliable speech timing, refusing upload')
        step = (bounds[right]-bounds[left]) / sum(weights)
        pos = bounds[left]
        for j, weight in enumerate(weights, left):
            times[j] = pos
            pos += step * weight
    times[-1] = duration
    # Guarantee legible positive durations even on duplicate timestamps.
    for i in range(1, len(tokens)):
        times[i] = max(times[i], times[i-1] + .095)
    for i in reversed(range(1, len(tokens))):
        times[i] = min(times[i], times[i+1] - .095)
    if times[1] < .07:
        raise RuntimeError('Voice timing too dense')
    words = [(round(times[i], 2), round(times[i+1], 2), w) for i,w in enumerate(tokens)]
    offset, boundaries = 0, [0.]
    for scene in item['scenes']:
        offset += len(scene['narration'].split())
        boundaries.append(times[offset])
    lengths = [b-a for a,b in zip(boundaries,boundaries[1:])]
    if offset != len(tokens) or min(lengths) < .45:
        raise RuntimeError('Invalid scene timing')
    item['scene_lengths'] = lengths
    mark_action(item, words)
    return words, len(anchors)


def validate(path, script):
    lines = path.read_text(encoding='utf-8').splitlines()
    actual = ' '.join(re.sub(r'\{.*?\}', '', l.split(',', 9)[-1]) for l in lines if l.startswith('Dialogue:'))
    if not actual or actual.split() != script.split():
        raise RuntimeError('Subtitle does not reproduce the complete narration')


def write_captions(out, item, raw, duration):
    parsed, anchored = align(item, raw, duration)
    header = r'''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,77,&H006BCBFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,6,3,2,115,155,465,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    lines = []
    for group in caption_groups(parsed):
        start, end = group[0][0], group[-1][1]
        text = ' '.join(x[2] for x in group)
        if len(text) > 35:
            raise RuntimeError('Subtitle exceeds safe width')
        # ASS karaoke uses measured word timings and includes inter-word pauses.
        pieces = []
        for i, (ws, we, word) in enumerate(group):
            safe = word.replace('\\', '').replace('{', '').replace('}', '')
            # ASS \k progresses through a single continuous timeline: include pauses
            # in the preceding word duration rather than inserting invisible karaoke tags.
            next_start = group[i+1][0] if i+1 < len(group) else we
            ticks = max(1, round((max(we, next_start) - ws) * 100))
            pieces.append(r'{\k' + str(ticks) + '}' + safe + (' ' if i < len(group)-1 else ''))
        size=min(77,1165//max(1,len(text)))
        caption = r'{\fs'+str(size)+r'\fscx96\fscy96\t(0,90,\fscx100\fscy100)}'+''.join(pieces)
        lines.append(f'Dialogue: 0,{ass_time(start)},{ass_time(end)},Default,,0,0,0,,{caption}')
    (out/'subtitles.ass').write_text(header + '\n'.join(lines) + '\n', encoding='utf-8')
    (out/'caption_qc.json').write_text(json.dumps({
        'words': len(parsed), 'aligned': anchored, 'groups': len(lines),
        'interpolated': len(parsed)-anchored,
        'safe_margins_px': {'left': 115, 'right': 155, 'bottom': 465},
        'script_complete': True,
    }, indent=2), encoding='utf-8')
    validate(out/'subtitles.ass', item['script'])
