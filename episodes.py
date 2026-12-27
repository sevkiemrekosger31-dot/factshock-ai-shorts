"""The catalogue: which episode airs next, and what YouTube shows below it.

Every episode is one JSON file in studio/episodes. PLAN fixes the running order of the hand-checked
ones, spreading topics and picture styles. Files added later by write_episode.py follow in the order
they were written.
"""
import json
from pathlib import Path
import re

KEEP = 5000                      # aired ids to remember, years of videos, so none comes back
FOLDER = Path(__file__).with_name('studio') / 'episodes'
PLAN = """
planets-in-the-gap
shark-older-than-the-usa
million-vs-billion-seconds
dinosaurs-other-side-of-galaxy
lightning-515-miles
all-water-in-one-ball
earth-dime-black-hole
penguin-10000-naps
paper-42-folds-moon
light-real-time
point-nemo-nearest-human
half-of-you-is-not-human
betelgeuse-instead-of-the-sun
underwater-waterfall
lincoln-air-in-your-lungs
everyone-in-one-ball
neutron-star-sugar-cube
whale-heartbeat-real-time
fall-through-the-earth
shuffled-deck
million-earths-in-the-sun
earth-history-in-one-day
your-2-million-ants
voyager-one-light-day
deepest-hole-on-earth
your-dna-to-the-sun
more-trees-than-stars
whale-holds-breath-3-hours
sitting-still-450000-mph
all-rivers-two-drops
egg-inside-your-grandmother
everest-in-the-trench
sun-loses-4-million-tons
lightning-17-seconds
cells-replaced-every-second
earths-center-is-younger
""".split()


def load(topic):
    episode = json.loads((FOLDER / f'{topic}.json').read_text(encoding='utf-8'))
    if episode['id'] != topic:
        raise ValueError(f'{topic}: file name and id differ')
    return episode


def catalogue():
    written = {p.stem for p in FOLDER.glob('*.json')}
    added = sorted(written - set(PLAN), key=lambda topic: (load(topic).get('written', ''), topic))
    return [topic for topic in PLAN if topic in written] + added


def unaired(history):
    seen = set(history)
    return [topic for topic in catalogue() if topic not in seen]


def choose_fact(history):
    """The next episode. A video is never published twice, so an empty shelf stops the run."""
    waiting = unaired(history)
    if not waiting:
        raise RuntimeError('No unaired episode left. Check the "FactShock - New Episodes" workflow.')
    return fact(load(waiting[0]))


def fact(episode):
    return dict(id=episode['id'], category=episode['category'], source=' '.join(episode['sources']), sources=episode['sources'])


def plain(text):
    """Caption markup removed: * marks a highlighted word, | a caption break."""
    return re.sub(r'\s+', ' ', text.replace('*', '').replace('|', ' ')).strip()


def youtube_description(item, fact):
    if item['topic_id'] != fact['id'] or item['script'] != ' '.join(s['narration'] for s in item['scenes']):
        raise ValueError('Description belongs to a different fact or script')
    return (item['description'] + '\n\n' + ' '.join(item['hashtags'][:5]) +
            '\n\nSources:\n' + '\n'.join(fact['sources']) +
            '\n\nNarration is AI-generated. Visuals are computer simulations drawn to the numbers in the video.')
