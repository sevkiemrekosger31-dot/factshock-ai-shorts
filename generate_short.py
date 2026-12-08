import base64
import json
import math
import os
import random
import re
import subprocess
import textwrap
import shutil
import time
from pathlib import Path

from openai import OpenAI

OUT = Path('output')
OUT.mkdir(exist_ok=True)
HISTORY = Path('fact_history.json')
CLIENT = OpenAI(api_key=os.environ['OPENAI_API_KEY'], timeout=180, max_retries=2)
MODEL = os.getenv('OPENAI_MODEL', 'gpt-4.1-mini')
IMAGE_MODEL = os.getenv('IMAGE_MODEL', 'gpt-image-2.6-flare')
# Migrate legacy workflow settings automatically.
if IMAGE_MODEL == 'gpt-image-1-mini':
    IMAGE_MODEL = 'gpt-image-2.6-flare'
TTS_MODEL = os.getenv('TTS_MODEL', 'gpt-4o-mini-tts')
VOICE = os.getenv('TTS_VOICE', 'onyx')
FPS = 25
SCENES = 6  # Six paid images, twelve shorter visual cuts

# Each fact is deliberately bounded to a verifiable statement; the model must not add unsupported claims.
FACTS = [
 {'id':'ny-name','topic':'Why New York has its name','fact':'The Dutch colonial settlement was called New Amsterdam. After the English took control in 1664, it was renamed New York in honor of the Duke of York.','source':'https://www.nyc.gov/site/records/about/history.page','category':'america'},
 {'id':'liberty-green','topic':'Why the Statue of Liberty is green','fact':'The Statue of Liberty has a copper exterior. Weathering over time created a green patina; the statue was originally copper colored.','source':'https://www.nps.gov/stli/learn/historyculture/index.htm','category':'america'},
 {'id':'yellowstone-colors','topic':'Yellowstone hot spring colors','fact':'The bright colors around many Yellowstone hot springs come from heat-loving microorganisms; different temperatures favor different communities.','source':'https://www.nps.gov/yell/learn/nature/hot-springs.htm','category':'america'},
 {'id':'las-vegas-name','topic':'The meaning of Las Vegas','fact':'Las Vegas is Spanish for the meadows. The name refers to the oasis and grassy areas found by travelers in the desert valley.','source':'https://www.britannica.com/place/Las-Vegas-Nevada','category':'america'},
 {'id':'schoolbus-yellow','topic':'Why American school buses are yellow','fact':'In 1939, a US conference on school transportation established a standardized yellow-orange color for school buses. Visibility was an important reason.','source':'https://americanhistory.si.edu/collections/object/nmah_1192256','category':'america'},
 {'id':'octopus-hearts','topic':'Three hearts of an octopus','fact':'Octopuses have three hearts: two pump blood to the gills and one pumps it to the rest of the body. Their blood uses copper-containing hemocyanin, which makes it blue.','source':'https://www.smithsonianmag.com/smart-news/why-do-octopuses-have-three-hearts-180981113/','category':'nature'},
 {'id':'dolphin-sleep','topic':'How dolphins sleep','fact':'Dolphins can rest one hemisphere of the brain at a time, helping them keep breathing and remain aware of their surroundings.','source':'https://oceanservice.noaa.gov/facts/dolphin_sleep.html','category':'nature'},
 {'id':'deep-ocean','topic':'The deepest known ocean location','fact':'Challenger Deep in the Mariana Trench is the deepest known part of the ocean, about 11 kilometers below sea level.','source':'https://oceanservice.noaa.gov/facts/oceandepth.html','category':'nature'},
 {'id':'ocean-glow','topic':'Why ocean water can glow','fact':'Some marine organisms produce light through bioluminescence. In certain conditions, blooms of microscopic plankton can make disturbed seawater glow at night.','source':'https://oceanservice.noaa.gov/facts/biolum.html','category':'nature'},
 {'id':'venus-day','topic':'Venus rotation and year','fact':'Venus takes about 243 Earth days to rotate once relative to the stars, while it takes about 225 Earth days to orbit the Sun. These figures describe sidereal rotation and orbital period.','source':'https://science.nasa.gov/venus/','category':'world'},
 {'id':'mars-blue','topic':'Blue sunsets on Mars','fact':'Near the setting Sun on Mars, fine atmospheric dust can make the sky appear bluish.','source':'https://science.nasa.gov/mars/','category':'world'},
 {'id':'iss-speed','topic':'Speed of the International Space Station','fact':'The International Space Station travels at roughly 28,000 kilometers per hour and orbits Earth approximately every 90 minutes.','source':'https://www.nasa.gov/international-space-station/','category':'world'},
 {'id':'earth-water','topic':'How much Earth water is salty','fact':'About 97 percent of Earth water is saline. Much of the freshwater is frozen or stored underground.','source':'https://www.usgs.gov/special-topics/water-science-school','category':'nature'},
 {'id':'webb-infrared','topic':'Why Webb observes infrared','fact':'The James Webb Space Telescope primarily observes infrared light to study distant galaxies, star formation in dusty regions and some exoplanet atmospheres.','source':'https://science.nasa.gov/mission/webb/','category':'world'},
 {'id':'grand-canyon','topic':'Grand Canyon formation','fact':'The Colorado River and erosion helped carve the Grand Canyon over millions of years.','source':'https://www.nps.gov/grca/learn/nature/geologicformations.htm','category':'america'},
 {'id':'death-valley','topic':'Death Valley extreme heat','fact':'Death Valley is known for extreme summer heat and includes Badwater Basin, the lowest point in North America.','source':'https://www.nps.gov/deva/learn/nature/index.htm','category':'america'},
 {'id':'sequoia','topic':'Giant sequoia trees','fact':'Giant sequoias are among the largest trees by volume, and some live for thousands of years.','source':'https://www.nps.gov/seki/learn/nature/giant-sequoias.htm','category':'america'},
 {'id':'old-faithful','topic':'Yellowstone geysers','fact':'Old Faithful erupts repeatedly because underground water is heated and pressurized in a natural plumbing system.','source':'https://www.nps.gov/yell/learn/nature/geysers.htm','category':'america'},
 {'id':'niagara','topic':'Niagara Falls geography','fact':'Niagara Falls consists of three waterfalls on the border of the United States and Canada.','source':'https://www.nps.gov/niag/index.htm','category':'america'},
 {'id':'moon-tides','topic':'Why ocean tides happen','fact':'The Moon’s gravity is the main driver of ocean tides, with the Sun also contributing.','source':'https://oceanservice.noaa.gov/education/tutorial_tides/','category':'nature'},
 {'id':'coral-animal','topic':'Corals are animals','fact':'Corals are animals made of tiny polyps, and many reef-building corals live with photosynthetic algae.','source':'https://oceanservice.noaa.gov/facts/coral.html','category':'nature'},
 {'id':'ocean-salt','topic':'Why the ocean is salty','fact':'Ocean salt comes largely from minerals carried by rivers and from geological processes on the seafloor.','source':'https://oceanservice.noaa.gov/facts/whysalty.html','category':'nature'},
 {'id':'ocean-currents','topic':'Ocean currents move heat','fact':'Ocean currents move water and redistribute heat around Earth.','source':'https://oceanservice.noaa.gov/education/tutorial_currents/','category':'nature'},
 {'id':'whale-mammal','topic':'Whales breathe air','fact':'Whales are mammals: they breathe air through lungs and nurse their young with milk.','source':'https://www.fisheries.noaa.gov/whales','category':'nature'},
 {'id':'shark-cartilage','topic':'Sharks have cartilage skeletons','fact':'Sharks have skeletons made primarily of cartilage rather than bone.','source':'https://oceanservice.noaa.gov/facts/shark.html','category':'nature'},
 {'id':'mantis-shrimp','topic':'Mantis shrimp punch','fact':'Some mantis shrimp use extremely fast club-like strikes to break the shells of prey.','source':'https://ocean.si.edu/ocean-life/invertebrates/mantis-shrimp','category':'nature'},
 {'id':'aurora','topic':'What causes northern lights','fact':'Auroras occur when energetic charged particles interact with gases in Earth’s upper atmosphere.','source':'https://www.swpc.noaa.gov/phenomena/aurora','category':'world'},
 {'id':'lightning','topic':'How lightning forms','fact':'Lightning is a powerful electrical discharge caused by charge separation in storms.','source':'https://www.weather.gov/safety/lightning-science-overview','category':'nature'},
 {'id':'rainbow','topic':'Why rainbows form','fact':'Rainbows form when sunlight is refracted, reflected and dispersed by water droplets.','source':'https://www.weather.gov/jetstream/rainbows','category':'nature'},
 {'id':'snowflakes','topic':'Snowflakes and temperature','fact':'Snow crystal shapes depend on temperature and humidity as they grow in clouds.','source':'https://www.noaa.gov/jetstream/clouds/snowflakes','category':'nature'},
 {'id':'moon-footprints','topic':'Footprints on the Moon','fact':'Without weather like Earth’s wind and rain, footprints on the Moon can remain for a very long time.','source':'https://science.nasa.gov/moon/','category':'world'},
 {'id':'moon-far-side','topic':'Far side of the Moon','fact':'The Moon rotates once per orbit, so nearly the same hemisphere faces Earth. The far side is not permanently dark.','source':'https://science.nasa.gov/moon/','category':'world'},
 {'id':'mars-olympus','topic':'Olympus Mons on Mars','fact':'Olympus Mons on Mars is the largest known volcano in the solar system.','source':'https://science.nasa.gov/mars/','category':'world'},
 {'id':'jupiter-storm','topic':'Jupiter Great Red Spot','fact':'Jupiter’s Great Red Spot is a giant long-lived storm in its atmosphere.','source':'https://science.nasa.gov/jupiter/','category':'world'},
 {'id':'saturn-rings','topic':'Saturn rings material','fact':'Saturn’s rings are made mostly of countless pieces of ice, with some rock and dust.','source':'https://science.nasa.gov/saturn/','category':'world'},
 {'id':'sunlight-earth','topic':'Sunlight travel time','fact':'Light from the Sun takes about eight minutes to reach Earth.','source':'https://science.nasa.gov/sun/','category':'world'},
 {'id':'sun-star','topic':'The Sun is a star','fact':'The Sun is a star powered by nuclear fusion in its core.','source':'https://science.nasa.gov/sun/','category':'world'},
 {'id':'earth-rotation','topic':'Why we have day and night','fact':'Earth’s rotation causes the cycle of day and night.','source':'https://science.nasa.gov/earth/','category':'world'},
 {'id':'seasons','topic':'Why Earth has seasons','fact':'Earth’s seasons are mainly caused by the tilt of its axis, not its changing distance from the Sun.','source':'https://science.nasa.gov/earth/','category':'world'},
 {'id':'plate-tectonics','topic':'Earth moving plates','fact':'Earth’s outer shell is divided into tectonic plates that move slowly over time.','source':'https://www.usgs.gov/programs/earthquake-hazards/science/tectonic-plates','category':'nature'},
 {'id':'earthquakes','topic':'What causes earthquakes','fact':'Many earthquakes occur when stress is suddenly released along faults in Earth’s crust.','source':'https://www.usgs.gov/programs/earthquake-hazards/science/earthquake-facts','category':'nature'},
 {'id':'volcanic-islands','topic':'How volcanic islands form','fact':'Some ocean islands form as lava erupts from underwater volcanoes and builds up above sea level.','source':'https://www.usgs.gov/programs/VHP','category':'nature'},
 {'id':'redwood','topic':'Coast redwood height','fact':'Coast redwoods are among the tallest living trees on Earth.','source':'https://www.nps.gov/redw/learn/nature/trees.htm','category':'america'},
 {'id':'everglades','topic':'Everglades slow-moving water','fact':'The Everglades is a vast subtropical wetland with water that flows slowly through the landscape.','source':'https://www.nps.gov/ever/learn/nature/index.htm','category':'america'},
]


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


def choose_fact(history):
    remaining=[f for f in FACTS if f['id'] not in history]
    if not remaining:
        # Rotate verified facts rather than halt scheduled publication.
        # Avoid the last five published topics when the pool cycles.
        recent=set(history[-5:])
        remaining=[f for f in FACTS if f['id'] not in recent]
        if not remaining:
            raise RuntimeError('No eligible verified topics available')
    # Favor US-specific facts while keeping topic diversity.
    weights=[2.2 if f['category']=='america' else 1.0 for f in remaining]
    return random.choices(remaining,weights=weights,k=1)[0]


def story(fact, revision=''):
    prompt=f'''Write an American-English, accurate, compelling "Did You Know?" vertical short.
Return ONLY valid JSON with keys: script, title, description, hashtags, visual_prompts.
Use ONLY the factual statements in FACT NOTES; never invent numbers, historical details, comparisons, quotes, causation, or scientific claims. You may add rhetorical questions, suspense and vivid NONFACTUAL imagery, but no unsupported facts. Avoid clickbait that misrepresents the fact.
Narration: approximately 110-130 spoken words, natural conversational US English, 45-55 seconds at a normal lively delivery; an irresistible truthful hook in the first sentence, a specific question, escalating reveal, satisfying factual answer, and a memorable final line. Every sentence must contribute new information or suspense. No filler, false claims, or generic introductions. No repeated 'Did you know' openings, no unnecessary subscribe requests.
Title under 65 characters, accurate and intriguing. Description two engaging sentences. hashtags array of 3-5 relevant hashtags. visual_prompts exactly {SCENES} distinct strings for photorealistic vertical 9:16 documentary scenes, strong foreground subject, depth and contrast, no captions/text/logos/watermarks, visually connected to story in order. Alternate wide establishing shots, macro details, explanatory scenes, and dramatic reveal. Keep central subject inside middle 70 percent of frame for mobile cropping. Do not show imaginary historical scenes as documentary photographs; use cinematic reconstructions where necessary. For scientific visuals request accurate educational visualizations.
TOPIC: {fact['topic']}
FACT NOTES: {fact['fact']}
SOURCE: {fact['source']}
REVISION: {revision}'''
    response=CLIENT.responses.create(model=MODEL,input=prompt,
        text={'format': {'type': 'json_object'}})
    raw=re.sub(r'^```(?:json)?\s*|\s*```$','',response.output_text.strip())
    data=json.loads(raw)
    if not isinstance(data, dict):
