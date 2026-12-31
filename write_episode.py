"""Keep the shelf full: write, check and save new episodes when few are left.

Runs in its own workflow, away from the daily videos, so a failure here never stops a release.
A new episode is only a JSON file. It is saved when
  1. the file is well formed and uses nothing the hand-checked episodes do not use,
  2. every shot draws a real, changing picture and the opening frame is full,
  3. a second model, which did not write it, confirms every number on the web,
  4. the same model sees no overlapping or misleading picture.
"""
import base64
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys

from episodes import FOLDER, catalogue, load, plain, unaired
from generate_short import SHORTEST, fill, load_history, pacing
from studio.check import copy, likeness, pictures, structure, vocabulary

SHELF = 6                        # three days: only an emergency, a free nightly task keeps 14 and more ready
PER_RUN, ATTEMPTS = 2, 4
WRITER = os.getenv('WRITER_MODEL') or 'gpt-6-sol'
CHECKER = os.getenv('CHECKER_MODEL') or 'gpt-6-luna'
BUDGET = float(os.getenv('WRITER_BUDGET_USD') or .50)
# USD per million tokens in and out, December 2026. Only used to stop early.
PRICES = {'gpt-6-sol': (2., 10.), 'gpt-6-luna': (.10, .50)}
SEARCH = .01

# Each family of pictures, with two hand-made episodes that show how to drive it.
FAMILIES = {
    'field': ('A field of glowing dots, up to a million real ones. For counts and shares.', ['your-2-million-ants', 'all-rivers-two-drops']),
    'orbs': ('Balls side by side at true relative size. For comparing sizes or volumes.', ['all-water-in-one-ball', 'betelgeuse-instead-of-the-sun']),
    'plunge': ('A vertical trip at true scale: up into the air, down into sea or rock. Feet. For heights and depths.', ['whale-holds-breath-3-hours', 'deepest-hole-on-earth']),
    'span': ('A straight line at true scale, in miles or years, with bodies, brackets and a traveller. For distance and time.', ['shark-older-than-the-usa', 'your-dna-to-the-sun']),
    'dial': ('A 24-hour clock that squeezes a long history into one day.', ['earth-history-in-one-day', 'penguin-10000-naps']),
}

HOUSE = """You write FactShock, 25-40 second vertical science Shorts for a US audience.
A viewer swipes in without choosing. They must think "wow, what is this?" on the first frame, stay for the
answer, and leave with one or two facts they will repeat today.

What makes a good one
- One startling, true comparison that can be DRAWN TO SCALE. Real numbers, miles, feet, tons, Fahrenheit.
- Talk to one person: "you", "your". Short spoken sentences. Tension, answer, then a bigger answer.
- Line 1 states the wow in at most 12 words. No question, no greeting, no "did you know".
- First full fact by line 3, the biggest reveal at 60-80 percent, then why it matters to the viewer.
- The last line leads straight back into the first one, so the video loops.
- Never say the same fact twice. Never ask for likes or subscriptions. No outro.

Never
- medical, diet, legal or money advice, politics, religion, war, crime, death of real people, disasters with victims, living persons
- facts that change by the month, records without a certifying body, anything scientists still dispute, unless the line says so
- hype words, emojis, hashtags inside lines, exclamation marks"""


class Spent(RuntimeError):
    pass


class Models:
    """The only place that talks to OpenAI."""

    def __init__(self):
        from openai import OpenAI
        self.client, self.cost = OpenAI(timeout=600, max_retries=2), 0.

    def ask(self, model, prompt, search=False, picture=None, limit=16000):
        if self.cost >= BUDGET:
            raise Spent(f'Budget of ${BUDGET:.2f} for this run is used up')
        content = [{'type': 'input_text', 'text': prompt}]
        if picture:
            content.append({'type': 'input_image', 'image_url': 'data:image/jpeg;base64,' + base64.b64encode(Path(picture).read_bytes()).decode()})
        extra = {'tools': [{'type': 'web_search'}]} if search else {}
        answer = self.client.responses.create(model=model, input=[{'role': 'user', 'content': content}], max_output_tokens=limit,
                                              reasoning={'effort': 'medium'}, **extra)
        rate = PRICES.get(model, (2., 10.))
        self.cost += (answer.usage.input_tokens * rate[0] + answer.usage.output_tokens * rate[1]) / 1e6
        self.cost += SEARCH * sum(item.type == 'web_search_call' for item in answer.output)
        return parse(answer.output_text)


def parse(text):
    """The JSON object inside an answer, with or without a code fence around it."""
    start, end = text.find('{'), text.rfind('}')
    if start < 0 or end < start:
        raise ValueError('No JSON in the answer')
    data = json.loads(text[start:end + 1])
    if not isinstance(data, dict):
        raise ValueError('Expected a JSON object')
    return data


def lines(e):
    """Everything a viewer hears or reads, for the fact check."""
    e, seen = fill(e, 32), []
    seen += [e['title'], e['description'], ' '.join(e['hook']), ' '.join(e['cover']['lines'])]
    for s in e['shots']:
        hud, big = s.get('hud') or {}, s.get('big') or {}
        shown = [str(hud.get(k)) for k in ('pill', 'text', 'num', 'rate', 'unit') if hud.get(k)] + [str(big[k]) for k in ('text', 'sub') if big.get(k)]
        for m in s.get('p', {}).get('marks', []) + s.get('p', {}).get('bodies', []) + s.get('p', {}).get('events_at', []):
            shown += [f"{m.get('name', '')} at {m.get('at')} {m.get('note', '')} radius {m.get('r')}"]
        seen.append(plain(s['say']) + (f"   [on screen: {'; '.join(shown)}]" if shown else ''))
    return '\n'.join(seen)


def idea(models, family, taken):
    about, _ = FAMILIES[family]
    return models.ask(WRITER, f"""{HOUSE}

Find ONE fact for the next episode. It must work with this picture: {about}
Search the web and use primary or institutional pages (NASA, NOAA, USGS, NIH, universities, museums, journals).
Do not repeat or slightly vary any of these: {'; '.join(taken)}

Answer with JSON only:
{{"id":"short-slug","title":"15-65 characters, names the subject and the surprise","category":"space|earth|animals|body|numbers|time",
"wow":"the comparison in one sentence","second":"a second fact worth repeating","facts":[{{"claim":"one number with its unit","url":"https://page that states it"}}]}}
Give 4 to 8 facts and check every figure on the page you name.""", search=True)


def draft(models, family, plan, notes='', previous=None):
    about, examples = FAMILIES[family]
    v = vocabulary()
    ask = f"""{HOUSE}

Write the episode as one JSON object in exactly the format of the two examples below.
Subject: {json.dumps(plan, ensure_ascii=False)}
Main picture, "scene":"{family}": {about}
Other scenes you may cut to: {', '.join(sorted(FAMILIES))}, void (empty space, only with props).

Rules of the format
- 11 to 13 shots. "say" is one spoken line of at most 70 characters. *stars* mark the highlighted words, | splits the caption, 5 words or fewer per part.
- "p" sets targets the camera glides to. Keys you leave out keep their value. The first shot of every scene, or of a shot with "cut":true, must set everything.
- Every shot changes the picture: a new target, a new mark, a cut. Never an empty p twice in a row.
- The first frame, at t=0, already shows the finished subject large. Use "from" only when its start also fills the screen.
- All positions, counts and radii are the true numbers, so the drawing is to scale. Feet in plunge, any one unit in span and orbs.
- "hud" is the counter at the top, "big" a headline (y 560 to 600). A hud stays until the next one. "hook" is two lines of at most 14 characters shown over the first frame.
- Add "sources" (the pages used) and "claims" (the facts list as given).
- Bodies: {', '.join(sorted(v['body']))}. Shapes: {', '.join(sorted(v['shape']))}. Colors: {', '.join(sorted(v['color']))}. Moods: {', '.join(sorted(v['mood']))}.
- Do not use sync, after, say_as, live, or {{...}} placeholders.

EXAMPLES
{json.dumps(load(examples[0]), ensure_ascii=False)}
{json.dumps(load(examples[1]), ensure_ascii=False)}"""
    if notes:
        ask += f'\n\nYOUR LAST VERSION\n{json.dumps(previous, ensure_ascii=False)}\n\nFix all of this and return the whole object again:\n{notes}'
    return models.ask(WRITER, ask + '\n\nAnswer with the JSON object only.')


def machine_check(e, others):
    """Everything that can be judged without a model."""
    wrong = structure(e)
    if wrong:
        return wrong
    banned = sorted({k for s in e['shots'] for k in s if k in ('sync', 'after', 'say_as')})
    if banned or '{' in json.dumps([s['say'] for s in e['shots']]):
        return [f'Not allowed here: {banned or "placeholders"}']
    if any(not re.match(r'https://[\w.-]+\.[a-z]{2,}/', str(u) + '/') for u in e['sources']):
        wrong.append('sources must be https links')
    for other in others:
        if other['id'] == e['id'] or likeness(e, other) > .5:
            wrong.append(f"Too close to {other['id']}")
    try:
        from studio.film import Film, guess
        film = Film(e, guess(e))
        wrong += pacing(film)
        if film.total < SHORTEST + 2:
            wrong.append(f'Only about {film.total:.0f} seconds long. Add a line')
        wrong += pictures(e)[0]
        film.cover('/tmp/factshock-cover.jpg')
    except Exception as exc:                             # a parameter the drawing code cannot use
        wrong.append(f'The drawing code failed: {type(exc).__name__}: {exc}')
    return wrong


def fact_check(models, e):
    """A model that did not write the script looks every number up."""
    result = models.ask(CHECKER, f"""You are a strict fact checker. Below is everything a science video says and shows.
List every factual claim and number, search the web for each one, and judge it against institutional or primary pages.
A rounded number is fine when it rounds correctly and the line says "about" or the like, or the rounding is obvious.
A comparison must also be arithmetically right: redo the calculation. Mark anything you cannot confirm as "unsure".

{lines(e)}

Answer with JSON only: {{"claims":[{{"claim":"...","verdict":"supported|wrong|unsure","why":"short","url":"https://..."}}]}}""", search=True)
    claims = result.get('claims') or []
    bad = [f"{c.get('claim')}: {c.get('verdict')}. {c.get('why', '')}" for c in claims if c.get('verdict') != 'supported']
    if len(claims) < 4:
        bad.append('Fewer than four checked claims')
    links = [c['url'] for c in claims if c.get('verdict') == 'supported' and str(c.get('url', '')).startswith('https://')]
    return bad, list(dict.fromkeys(links))


def look(models, e):
    """Show the drawn storyboard to a model and ask what a viewer would stumble over."""
    from studio.film import guess, stills
    sheet = '/tmp/factshock-sheet.jpg'
    stills(e, guess(e), pictures(e)[1], sheet)
    said = '\n'.join(f'{i}. {plain(s["say"])}' for i, s in enumerate(e['shots'], 1))
    result = models.ask(CHECKER, f"""Storyboard of a vertical video, read left to right, top to bottom. Frame 1 is the opening frame, then one frame per line:
{said}
Report only real defects: text covering other text, a label cut off at the edge, a line whose subject is not on screen, a picture that contradicts the line.
Answer with JSON only: {{"defects":["frame N: ..."]}}  An empty list is a good result.""", picture=sheet)
    return [str(d) for d in result.get('defects') or []]


def write_one(models, family, others):
    plan = idea(models, family, [o['title'] for o in others])
    print(f"Idea: {plan.get('title')}", flush=True)
    e, notes = None, ''
    for turn in range(3):
        e = draft(models, family, plan, notes, e)
        wrong = machine_check(e, others)
        if not wrong:
            wrong = look(models, e)
        if not wrong:
            wrong, links = fact_check(models, e)
            if not wrong:
                final = copy(e)
                final['sources'] = links[:5] or e['sources']
                final['written'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
                return final
        notes = '\n'.join('- ' + w for w in wrong[:12])
        print(f'Version {turn + 1} rejected:\n{notes}', flush=True)
    return None


def main(models=None):
    history = load_history()
    waiting = unaired(history)
    print(f'{len(waiting)} episodes waiting, {SHELF} wanted', flush=True)
    if len(waiting) >= SHELF:
        return 0
    models = models or Models()
    others, made, order = [load(t) for t in catalogue()], 0, list(FAMILIES)
    for attempt in range(ATTEMPTS):
        if made == PER_RUN or made + len(waiting) >= SHELF:
            break
        family = order[(len(others) + attempt) % len(order)]
        try:
            e = write_one(models, family, others)
        except Spent as stop:
            print(f'::warning::{stop}')
            break
        except (ValueError, KeyError, TypeError) as exc:
            print(f'Attempt {attempt + 1} dropped: {type(exc).__name__}: {exc}', flush=True)
            continue
        if e:
            (FOLDER / f"{e['id']}.json").write_text(json.dumps(e, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
            others.append(e)
            made += 1
            print(f"Saved {e['id']}: {e['title']}", flush=True)
    print(f"{made} new episodes, about ${getattr(models, 'cost', 0):.2f}", flush=True)
    if len(waiting) + made <= 4:
        print(f'::error::Only {len(waiting) + made} episodes left. Videos stop when none are left.')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
