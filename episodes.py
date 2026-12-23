"""Editorial rotation, episode outlines and a hand-written opening episode."""
import json
import unicodedata
import re
from pathlib import Path

TOPICS = json.loads(Path(__file__).with_name("topics.json").read_text(encoding="utf-8"))
# Both daily slots get a mixture. Per twenty uploads: 6 US, 4 body, 4 animals,
# 3 space, 3 everyday. Rotate which slot gets the extra space/everyday story.
ORDER = "ACBDAEBCADCAEBACDBAE"
CATEGORIES = dict(A="america", B="body", C="animals", D="space", E="everyday")
SCENES = 9
MOTIONS = ("detail", "pull", "left", "push", "up", "reveal", "right", "push", "pull")


def rotation():
    buckets = {name: iter([f for f in TOPICS if f['category'] == name])
               for name in CATEGORIES.values()}
    order = ORDER + ORDER.translate(str.maketrans('DE', 'ED')) + ORDER
    return [next(buckets[CATEGORIES[key]]) for key in order]


def choose_fact(history):
    # Resume from the last new-format ID, including after history is trimmed.
    # Unseen topics win if a historical run skipped an entry.
    planned = rotation()
    positions = {topic['id']: i for i, topic in enumerate(planned)}
    latest = next((positions[t] for t in reversed(history) if t in positions), -1)
    upcoming = planned[latest+1:] + planned[:latest+1]
    seen = set(history)
    return next((f for f in upcoming if f['id'] not in seen), upcoming[0])


def pilot():
    pairs = [
        ("Who widened this crack?", "Macro of the famous wide jagged repair gap at the bronze Liberty Bell's lower lip, grazing amber light, dark interior."),
        ("Look closely at the Liberty Bell in Philadelphia.", "Entire Liberty Bell suspended under its massive timber yoke in Philadelphia, sunlit museum windows behind it."),
        ("See those little marks along the edge?", "Conservation macro, a few rounded drill impressions on the side of the dark jagged gap at the lower lip of the Liberty Bell, USA, cool museum window light."),
        ("More than forty came from a drill.", "Oblique macro down the line of shallow circular drill impressions along the bronze gap, nearest marks in focus."),
        ("Back in eighteen forty-six, the split was much thinner.", "Historical reconstruction before repair, close-up of the lower rim of the Philadelphia Liberty Bell with a hairline split in otherwise undecorated metal, cool blue dawn light."),
        ("Metalworkers actually opened it up, hoping to stop it spreading.", "Philadelphia, 1846 workshop reenactment. Gloved hands of a craftsman examining the narrow split at the base of the Liberty Bell with a period hand drill. Tight on tools against bronze."),
        ("They wanted to bring back the bell's sound.", "Low angle looking inside a still bronze bell at the hanging iron clapper, warm reflections."),
        ("Then a second crack crept higher, silencing the bell.", "Raking sidelight reveals a very fine fissure continuing up from the wide repaired gap, bronze surface, vertical view."),
        ("Which did you spot first, the damage or the repair?", "Front three-quarter museum portrait of the Liberty Bell echoing the first frame, repaired gap center, pulls back to the whole bell."),
    ]
    return dict(title="Look Closer at the Liberty Bell’s Crack",
                description="Follow the tool marks on Philadelphia’s Liberty Bell. One detail reveals what metalworkers tried to save.",
                hashtags=["#AmericanHistory", "#LibertyBell", "#Shorts"],
                scenes=[dict(narration=n, visual=v) for n, v in pairs])


def prompt(fact, target, revision, revisit):
    # The narrator and motion renderer use the same topic-specific cue.
    cue = fact['cue']
    opening = ("Start with a different question in at most five words. Avoid: " if revisit
               else "Start with this exact quick question: ") + fact['hook']
    return f"""Write a US English micro-documentary as JSON with title, description, hashtags and scenes.
A single narrator is talking to one friend. Use ONLY the factual notes below, including for metadata.
Do not add names, dates, causes, universal claims, new numbers or medical advice. Do not speak production notes.
Title under 65 characters. Name the specific subject and the change the viewer can see.
Make the title understandable without the thumbnail. Never use generic hype or an unnamed "this".
Two short sentences in description. Three relevant English hashtags including #Shorts.
Write exactly {SCENES} scenes, each with two plain strings: narration and visual.
Aim for {target} words total including the opening. Write numbers as spoken words. Use contractions and varied rhythm.
{opening}
Make scene 1 show the exact object behind the question. Give a concrete answer in the first 15 words. Scene 2 shows the answer already in action. Name the subject by scene 2. Never repeat the opening or ask another question in scenes 2 through 8.
Scene 3 compares the visible clues in shots 1 and 2. Scene 4 moves close enough to see what changes. Scene 5 is a local animation of "{cue}". Explain that exact change in simple English during this beat. Follow one object from cause through effect. Scene 6 shows its effect, scene 7 compares shots 6 and 8, and scene 8 explains the consequence. Use only supported causal links.
Scene 9 returns to the opening image. Show what the viewer can now recognize there. End with a specific observation or an earned question about that detail. No vote, quiz, recap, or engagement bait.
The full-screen illustrations will be shots 1, 2, 4, 6 and 8. Specify five unmistakably different compositions for those, each with a different action or scale. The other beats compare these shots in motion. Keep the subject scientifically credible. Never omit a measurement unit. No imperative inviting unsafe experiments.
No channel intros, calls to like or subscribe, generic superlatives, rhetorical filler, or repeated facts.
Keep each beat short, about 6 to 11 words after the opener. No direction tags. Use punctuation for breathing.
Each visual is a self-contained English image prompt of at most 45 words. Name the subject in each one.
Vary the framing across the shots: macro evidence, wide context, action, process detail, comparison, result.
Use one image per scene. Never request labels, diagrams with text, maps, charts or collages. Keep continuity.
Represent unseen processes as accurate scientific illustrations. No injuries or distress. No invented anatomy.
{revisit}
NOTES: {fact['fact']}
{revision}"""


def prepare(data, fact, revisit=False):
    scenes = data["scenes"]
    if not isinstance(scenes, list) or len(scenes) != SCENES:
        raise ValueError(f"Need exactly {SCENES} scenes")
    if revisit:
        question = scenes[0]["narration"].strip()
        if not question.endswith("?") or len(question.split()) > 5 or question.casefold() == fact["hook"].casefold():
            raise ValueError("Use a fresh opening question, up to five words")
    else:
        scenes[0]["narration"] = fact["hook"]
    for index, scene in enumerate(scenes):
        for field in ("narration", "visual"):
            value = scene[field]
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Missing " + field)
            scene[field] = " ".join(value.split())
        line = re.sub(r"\s*[—–]\s*", ", ", scene["narration"])
        line = re.sub(r"\s+-\s+", ", ", line)
        line = re.sub(r"\s+([,.!?])", r"\1", line)
        scene["narration"] = line
        if any(not re.search(r"[a-z0-9]", unicodedata.normalize("NFKD", w.casefold())) for w in line.split()):
            raise ValueError("Avoid isolated punctuation")
        if re.search(r"[\[\]{}<>\\]", line) or any(len(w) > 21 for w in line.split()):
            raise ValueError("Use short plain spoken words without tags")
        if len(line.split()) > 16:
            raise ValueError("Use shorter beats")
        scene["motion"] = MOTIONS[index]
        scene["effect"] = {1: "whoosh", 3: "tick", 7: "reveal"}.get(index, "none")
    for key in ("visual", "narration"):
        if len({s[key].casefold() for s in scenes}) != SCENES:
            raise ValueError("Repeated " + key)
    if "?" in scenes[1]["narration"]:
        raise ValueError("Give the viewer a concrete fact after the opening question")
    if not scenes[-1]["narration"].endswith(("?", ".", "!")):
        raise ValueError("Finish with a complete thought about the opening detail")
    data["script"] = " ".join(x["narration"] for x in scenes)
    if not 53 <= len(data["script"].split()) <= 101:
        raise ValueError("Check spoken word target")
    for key in ("title", "description"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError("Missing " + key)
    tags = data.get("hashtags")
    data["hashtags"] = list(dict.fromkeys(["#Shorts"] + [
        t for t in (tags if isinstance(tags, list) else [])
        if isinstance(t, str) and re.fullmatch(r"#[A-Za-z0-9_]+", t) and t.lower() != "#shorts"
    ]))[:5]
    data["visual_prompts"] = [s["visual"] for s in scenes]
    data["category"] = fact["category"]
    data["topic_id"] = fact["id"]
    return data


# The spoken lines match the renderer: shots 3 and 7 compare the adjacent
# illustrations, shot 5 is animated locally and shot 9 returns to shot 1.
# First takes only. Revisited topics must be written from another perspective.
FEATURES = {
    'bridge-stripes': (
        'Why the Navy Wanted Stripes on the Golden Gate Bridge',
        'The Navy wanted ships to spot the bridge. Look at the same tower against the hillside and the open sky.',
        '#GoldenGateBridge', '#Design',
        [
            ('A striped Golden Gate Bridge?', 'A visibly miniature architectural study on a wooden workbench. A model Golden Gate Bridge tower with bold black and yellow stripes on a small plinth, unfinished wooden surroundings. Only a proposal model, never a real striped bridge.'),
            ('The real bridge wears International Orange.', 'A real International Orange Golden Gate Bridge tower in daylight. Its lower half against warm russet hills and upper half against clear blue sky. Show one continuous tower centered in frame, not two views.'),
            ('The Navy proposed stripes so ships could spot it easily.', 'Compare the real orange tower to the proposed striped model.'),
            ('Picture the view from the deck of a ship.', 'View from ship deck through the actual orange Golden Gate Bridge, silver ship railing at bottom edge, immense steel roadway overhead, one orange tower to the left. No stripes.'),
            ('Irving Morrow chose a single color instead. Watch the stripes disappear.', 'Animate the transition from the proposed striped bridge to International Orange.'),
            ('Against the hills, that orange echoes the warm landscape.', 'Telephoto ground view of the actual unstriped Golden Gate Bridge tower, deep orange steel in front of rust-colored warm hills. Tower centered against land, minimal sky.'),
            ('Now move that same tower against water and sky.', 'Compare the tower against warm hills and against blue water.'),
            ('Suddenly, the orange stands out to passing ships.', 'Offshore view of the unstriped Golden Gate Bridge, International Orange tower and cables silhouetted against blue sky above open blue water. A passing ship low in frame. No hills behind tower.'),
            ('Those stripes stayed on the drawing board.', 'Return to the proposal model on the workbench.'),
        ]),
    'cuttlefish-colors': (
        'How a Cuttlefish Makes a Dark Patch Disappear',
        'Watch a patch of skin change size. A cuttlefish can use the same trick to hide or stand out.',
        '#Cuttlefish', '#Camouflage',
        [
            ('How does cuttlefish camouflage work?', 'Close portrait of one common cuttlefish over pale speckled sand. Its low oval mantle nearly merges with the seabed. Show its W-shaped pupil in the center.'),
            ('A cuttlefish can shrink tiny pigment sacs in its skin.', 'Macro scientific view of a real cuttlefish mantle with tiny brown dots scattered on cream skin. Center a patch of fine brown dots.'),
            ('Look at the specks around that eye.', 'Compare the eye and the small patches in the mantle.'),
            ('Each sac sits inside a cell called a chromatophore.', 'Scientific surface close-up, one rust-brown cuttlefish chromatophore among much smaller ones in a field of pale skin, viewed directly from above.'),
            ('Tiny muscles stretch it wide. Watch it shrink back.', 'Show one pigment sac expanding then contracting, seen from above.'),
            ('When many expand together, a dark patch appears.', 'Close oblique view of a living cuttlefish with broad rust-brown mottled patches across an otherwise cream mantle over pale sand.'),
            ('That same trick can make the animal stand out.', 'Compare the mottled skin with the bold display.'),
            ('A cuttlefish can flash bold patterns for a display.', 'Whole common cuttlefish showing striking dark zebra bands against the pale seabed, eye and oval mantle centered.'),
            ('Back on the sand, the eye gives it away.', 'Return to the W-shaped pupil against the pale seafloor.'),
        ]),
    'marble-line': (
        'Why the Washington Monument Changes Color Partway Up',
        'A color change marks a long pause in construction. Look closely at the stone along the seam.',
        '#WashingtonMonument', '#Architecture',
        [
            ('Why does the marble change?', 'A close view of the Washington Monument in DC where the two large areas of subtly different off-white marble meet. Horizontal boundary centered, clear mortar joints, no painted stripe.'),
            ('That line on the Washington Monument marks a construction break.', 'Telephoto view of the full Washington Monument obelisk in Washington DC against clear sky. Subtle color change about a third of the way up. Center the shaft.'),
            ('Look how low it sits on the tower.', 'Compare the marble boundary to the full height.'),
            ('In eighteen fifty-four, the money ran out. Work stopped.', 'Mid nineteenth century Washington DC historical reconstruction. Flat-topped unfinished Washington Monument only about one third of its final height in an open field. No pyramid cap.'),
            ('Years later, construction resumed with marble from another quarry.', 'Build the upper portion of the obelisk above the original section.'),
            ('That stone went into the upper two thirds.', 'View from below looking up the finished Washington Monument in DC. Show the smooth pale blocks of the upper section and the pyramid cap.'),
            ('At first, the two sections looked remarkably similar.', 'Compare the pale stone at the top with a close view at the join.'),
            ('Today you can even spot a third marble at the join.', 'Raking light close-up of the Washington Monument marble at the construction boundary, including a narrow intermediate band with a slightly different tone. Restrained natural color.'),
            ('A long pause, written right across the stone.', 'Return to the subtle seam across the shaft.'),
        ]),
    'soda-bubbles': (
        'Why Soda Starts Fizzing When You Open It',
        'The gas is already inside. Watch what happens when the pressure drops.',
        '#Carbonation', '#EverydayScience',
        [
            ('Why does soda fizz?', 'Macro shot of bright amber soda fizzing at the opening of a freshly opened unbranded silver can. Backlight catches the fine bubbles.'),
            ('Those bubbles are carbon dioxide that was dissolved in the soda.', 'Underwater macro of tiny rising carbon dioxide bubbles in translucent golden soda. One crisp bubble in the center, backlit.'),
            ('The gas was there before you saw a single bubble.', 'Compare the fizz at the opening with individual bubbles.'),
            ('Cold soda can hold extra gas under pressure.', 'An unopened chilled aluminum soda can with an intact silver pull tab and condensation, looking down at the sealed lid.'),
            ('The tab opens. Pressure drops and bubbles grow.', 'Section of a can opening and bubbles expanding in the drink.'),
            ('In a shaken can, soda can spray over the rim.', 'A previously shaken unbranded silver soda can with golden foam spraying from its open tab in a dark studio. No people.'),
            ('Look at all the foam packed into that opening.', 'Compare the vigorous spray with the dense foam at the rim.'),
            ('Bubbles left by shaking expand fast enough to push liquid out.', 'Extreme macro at the rim of an open silver soda can. A thick mass of glistening bubbles lifts amber liquid over the rim.'),
            ('Even a quiet fizz starts with that drop in pressure.', 'The original gentle fizz at the opening.'),
        ]),
    'goosebumps': (
        'The Tiny Muscles That Give You Goosebumps',
        'A hair stands up and the skin puckers. Look just below the surface to see what pulls it.',
        '#Goosebumps', '#HumanBody',
        [
            ('What lifts these hairs?', 'Macro of fine hairs standing upright on a healthy adult forearm with natural subtle goosebumps. Soft cold daylight and raking shadows.'),
            ('Tiny muscles in your skin pull them upright.', 'Clean educational cutaway illustration of a hair growing out of a single follicle in healthy skin. A fine oblique muscle band joins the side of the follicle to the upper dermis.'),
            ('Each little bump has a connection beneath the surface.', 'Compare the skin texture and the follicle just below.'),
            ('Cold can trigger the muscle attached to a hair follicle.', 'Close cutaway medical illustration focused on the slender arrector pili muscle angled from a tilted hair follicle to the upper dermis, simple neutral background.'),
            ('As it contracts, the hair tilts up and the skin puckers.', 'Animate a hair rotating upright as the skin puckers.'),
            ('Now picture that happening across a coat of fur.', 'Macro of a thick healthy mammal winter coat. Raking side light across lifted fur, individual guard hairs visible.'),
            ('Compare that thick fur with the fine hairs on your arm.', 'Contrast raised fur and fine hairs in daylight.'),
            ('Raised fur traps insulating air. We have much less body hair.', 'Soft side view of a healthy human forearm with fine sparse upright hairs in cool daylight, dark background.'),
            ('Yet our skin still gives us goosebumps.', 'Return to a single cluster of tiny goosebumps.'),
        ]),
    'sailing-rocks': (
        'What Pushes Rocks Across Death Valley?',
        'A moving sheet of ice can leave a trail in the desert. Follow the path back to the rock.',
        '#DeathValley', '#Geology',
        [
            ('Who dragged these rocks?', 'Racetrack Playa, Death Valley. A dark rock at the exact end of a long narrow furrow in pale dry cracked mud. High oblique shot, trail extending into distance.'),
            ('In Death Valley, one answer is a sheet of ice.', 'Winter reconstruction at Racetrack Playa. A broad panel of paper-thin floating ice touching a protruding brown rock in a very shallow pond. Low desert hills.'),
            ('The trail can outlast the ice that made it.', 'Compare the dry trail with the floating ice edge.'),
            ('On rare winter nights, shallow water freezes around the stones.', 'Quiet oblique winter view over the Racetrack Playa under a cold dawn sky. A thin unbroken ice surface surrounds protruding stones, no snow.'),
            ('Light winds push the broken ice against the stones.', 'Show floating ice pushing against a stone resting on soft mud.'),
            ('The push comes from the side, right at the waterline.', 'Close side view of a broad sheet of very thin translucent ice meeting the side of a small rough stone resting on mud in shallow water at Racetrack Playa.'),
            ('The rock slides through soft mud, carving a track.', 'Compare the stone in the wet playa to its dried track.'),
            ('Nearby stones can move together, leaving parallel trails.', 'Elevated view across dry Racetrack Playa. Two rough stones with separate long parallel furrows behind them in warm pale cracked mud.'),
            ('When the pond dries, only the tracks tell the story.', 'Return to the single dry furrow ending at a stone.'),
        ]),
    'titan-rain': (
        'What Fills the Lakes on Saturn’s Moon Titan?',
        'Titan has rain, rivers and seas. The liquid along its shores is very different from the water on Earth.',
        '#Titan', '#Saturn',
        [
            ('What fills these lakes?', 'Scientific illustration of Titan. Oblique aerial close-up of a branching shoreline where a winding dark river opens into a still dark hydrocarbon lake, rust-colored ground, amber haze. No vegetation, blue water or buildings.'),
            ('On Titan, these lakes hold liquid methane and ethane.', 'Scientific illustration of Titan from high above the ground, many irregular dark hydrocarbon lakes in muted ocher terrain, amber haze at distant horizon. No Earth features.'),
            ('That winding line beside the lake is a river.', 'Compare the shape of the river to the wide lake basin.'),
            ('Above it, clouds gather over Saturn’s largest moon.', 'Scientific view from above Titan, golden hazy atmosphere with a few clouds above a dark shoreline, curved horizon against space, warm ocher tones.'),
            ('Out of those clouds falls a rain of liquid methane.', 'Animate rain falling through amber haze into a pool of liquid hydrocarbons.'),
            ('A drop hits the lake and sends out little rings.', 'Close scientific illustration at the shore of Titan. A few drops make delicate rings on a dark glassy pool of liquid hydrocarbons. Low amber light and bare ground, no blue water.'),
            ('Those tiny ripples could fool you into thinking it’s water.', 'Compare the ripples with a broad hydrocarbon sea.'),
            ('Even the vast seas here are filled with liquid hydrocarbons.', 'Low viewpoint along Titan’s broad dark hydrocarbon sea, bare rocky shoreline in foreground, distant horizon vanishing in thick amber haze. No blue sea or Earth features.'),
            ('That familiar river runs with hydrocarbons, too.', 'Return to the winding river mouth and dark lake.'),
        ]),
}


def feature(topic_id):
    title, description, tag, second_tag, lines = FEATURES[topic_id]
    return dict(title=title, description=description, hashtags=['#Shorts', tag, second_tag],
                scenes=[dict(narration=words, visual=visual) for words, visual in lines])
