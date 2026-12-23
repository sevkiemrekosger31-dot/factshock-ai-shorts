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
    opening = ("Start with a different question in at most five words. Avoid: " if revisit
               else "Start with this exact quick question: ") + fact['hook']
    return f"""Write a US English micro-documentary as JSON with title, description, hashtags and scenes.
A single narrator is talking to one friend. Use ONLY the factual notes below, including for metadata.
Do not add names, dates, causes, universal claims, new numbers or medical advice. Do not speak production notes.
Title under 65 characters. Name the specific subject and the change the viewer can see.
Make the title understandable without the thumbnail. Never use generic hype or an unnamed "this".
Two short sentences in description. Three relevant English hashtags including #Shorts.
Write exactly {SCENES} scenes, each with two plain strings: narration and visual.
Aim for {target} words total including the questions. Write numbers as spoken words. Use contractions and varied rhythm.
{opening}
Make scene 1 show the exact object behind the question. Scene 2 must answer it in part or in full with one specific observable fact. Name the subject by scene 2. Never repeat the opening or ask another question in scenes 2 through 8.
Scene 3 compares the visible clues in shots 1 and 2. Scene 4 moves close enough to see what changes. Scene 5 explains the mechanism in simple English. Scene 6 shows its effect, scene 7 compares shots 6 and 8, and scene 8 explains the consequence. Use only supported causal links.
Scene 9 returns to the opening image. Ask about an exact detail in that image which the explanation makes newly meaningful. Avoid quiz prompts and "did you know" endings.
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
    if not scenes[-1]["narration"].endswith("?"):
        raise ValueError("Finish on a viewer question")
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
            ('The Navy proposed stripes. They never made it onto the bridge.', 'A real International Orange Golden Gate Bridge tower in daylight. Its lower half against warm russet hills and upper half against clear blue sky. Show one continuous tower centered in frame, not two views.'),
            ('They wanted ships to spot it easily.', 'Compare the real orange tower to the proposed striped model.'),
            ('Picture the view from the deck of a ship.', 'View from ship deck through the actual orange Golden Gate Bridge, silver ship railing at bottom edge, immense steel roadway overhead, one orange tower to the left. No stripes.'),
            ('Irving Morrow chose one color instead. International Orange.', 'Animate the transition from the proposed striped bridge to International Orange.'),
            ('Against the hills, that orange echoes the warm landscape.', 'Telephoto ground view of the actual unstriped Golden Gate Bridge tower, deep orange steel in front of rust-colored warm hills. Tower centered against land, minimal sky.'),
            ('Now move that same tower against water and sky.', 'Compare the tower against warm hills and against blue water.'),
            ('Suddenly, the orange stands out to passing ships.', 'Offshore view of the unstriped Golden Gate Bridge, International Orange tower and cables silhouetted against blue sky above open blue water. A passing ship low in frame. No hills behind tower.'),
            ('From the deck, would you pick stripes or orange?', 'Return to the proposal model on the workbench.'),
        ]),
    'titan-rain': (
        'What Fills the Lakes on Saturn’s Moon Titan?',
        'Titan has rain, rivers and seas. The liquid along its shores is very different from the water on Earth.',
        '#Titan', '#Saturn',
        [
            ('What fills these lakes?', 'Scientific illustration of Titan. Oblique aerial close-up of a branching shoreline where a winding dark river opens into a still dark hydrocarbon lake, rust-colored ground, amber haze. No vegetation, blue water or buildings.'),
            ('On Titan, those dark pools hold liquid hydrocarbons.', 'Scientific illustration of Titan from high above the ground, many irregular dark hydrocarbon lakes in muted ocher terrain, amber haze at distant horizon. No Earth features.'),
            ('That winding line beside the lake is a river.', 'Compare the shape of the river to the wide lake basin.'),
            ('You’re looking at Saturn’s largest moon, wrapped in a thick atmosphere.', 'Space illustration of Titan as a single ocher spherical moon, soft thick golden atmospheric rim lit against dark space. No additional planets or text.'),
            ('Clouds form there, and rain falls from them.', 'Animate rain falling through amber haze into a pool of liquid hydrocarbons.'),
            ('Follow a drop down to the surface.', 'Close scientific illustration at the shore of Titan. A few drops make delicate rings on a dark glassy pool of liquid hydrocarbons. Low amber light and bare ground, no blue water.'),
            ('Those tiny ripples could fool you into thinking it’s water.', 'Compare the ripples with a broad hydrocarbon sea.'),
            ('Titan’s seas contain methane and ethane in liquid form.', 'Low viewpoint along Titan’s broad dark hydrocarbon sea, bare rocky shoreline in foreground, distant horizon vanishing in thick amber haze. No blue sea or Earth features.'),
            ('Can you trace the river all the way to the lake?', 'Return to the winding river mouth and dark lake.'),
        ]),
}


def feature(topic_id):
    title, description, tag, second_tag, lines = FEATURES[topic_id]
    return dict(title=title, description=description, hashtags=['#Shorts', tag, second_tag],
                scenes=[dict(narration=words, visual=visual) for words, visual in lines])
