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


def opening_lines(fact):
    """Use the same lead for writing, duration edits and final narration."""
    if fact.get('follow'):
        return fact['hook'], fact['follow']
    if fact['id'] in FEATURES:
        return fact['hook'], FEATURES[fact['id']][4][1][0]
    return (fact['hook'],)


def prompt(fact, target, revision, revisit):
    cue = fact['cue']
    previous = opening_lines(fact)
    if revisit:
        opening = ('Choose a new angle on the evidence. Open with a different specific '
                   'action, contrast or question in up to five words. Avoid: ' + ' '.join(previous))
    else:
        opening = 'Copy this narration exactly, one line per scene:\n' + '\n'.join(
            f'{i}. {line}' for i,line in enumerate(previous,1))
    return f"""Write a US English micro-documentary as JSON with title, description, hashtags and scenes.
Tell one friend something they can see. Use ONLY the supplied facts, including for metadata. No invented dates, names, mechanisms, universal claims or medical advice.
Title under 65 characters. Name the subject and the unexpected event in plain words. No vague pronouns or hype. Two short description sentences. Three English hashtags including #Shorts.
Exactly {SCENES} scenes, each with strings narration and visual. Aim for {target} words of speech including the opening. Vary rhythm. Spell out numbers, keep units. No direction tags.
{opening}
Scene 1 opens mid-event, with the surprising detail large and clear on mute. No establishing shot. Within 15 words the viewer hears a cause or contradiction. Scene 2 shows that clue in action. Identify the subject by scene 2. Never repeat the hook or ask another question in scenes 2-8.
Scene 3 compares the visible evidence in shots 1 and 2. Scene 4 isolates the changing part. Scene 5 animates "{cue}" locally. Explain that movement in plain English as it happens. Scene 6 shows its effect. Scene 7 compares shots 6 and 8. Scene 8 gives a specific consequence. Follow one cause through each step.
Scene 9 returns to the first image. Point out a detail the viewer can now explain. End with a complete observation or an earned question. No recap, CTA or cliffhanger.
Give each beat one new clue in 6-11 words after the opener. Use natural punctuation. No filler, intros, generic invitations to look, repeated facts, unsafe experiments or production notes in speech.
Each visual is a standalone English image prompt, up to 45 words. Name the subject. Shots 1, 2, 4, 6 and 8 are five distinct illustrations. Change scale or action while keeping the same subject. Other shots compare them in motion. One composition per image. No labels, maps, charts, collages or text. Illustrate invisible mechanisms accurately. No invented anatomy, injuries or distress.
NOTES: {fact['fact']}
{revision}"""


def prepare(data, fact, revisit=False):
    scenes = data["scenes"]
    if not isinstance(scenes, list) or len(scenes) != SCENES:
        raise ValueError(f"Need exactly {SCENES} scenes")
    if revisit:
        lead = " ".join(scenes[0]["narration"].split())
        if len(lead.split()) > 5 or lead.casefold() == fact["hook"].casefold():
            raise ValueError("Use a fresh opening action or question, up to five words")
    else:
        for scene, lead in zip(scenes, opening_lines(fact)):
            scene["narration"] = lead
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
        raise ValueError("Give the viewer a concrete fact after the opening line")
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
        'Where the Money Ran Out on the Washington Monument',
        'Find the point where the tower changes color. A closer look reveals a third kind of stone.',
        '#WashingtonMonument', '#Architecture',
        [
            ('The money ran out here.', 'Washington Monument in Washington DC in strong side light. Show the obelisk clearly, with the subtle horizontal change from warmer to paler marble a third of the way up. Slight low angle, blue sky. No artificial stripe.'),
            ('Builders stopped work on the Washington Monument in eighteen fifty-four.', 'Historical reconstruction of the unfinished Washington Monument in Washington DC in the mid nineteenth century. A short broad square marble stump, flat top, about a third of its eventual height, open field. No cap, dome, modern skyline or scaffolding.'),
            ('That flat top lines up with the color change.', 'Compare the truncated shaft with the horizontal change in marble on the completed tower.'),
            ('For years, that was the entire monument.', 'Ground-level historical reconstruction of the unfinished flat-topped, short Washington Monument in an open field. Distant period wagon for scale. Pale marble masonry and a bare level top against empty sky.'),
            ('When work resumed, the builders got marble from another quarry.', 'Build the upper two thirds of the Washington Monument, retaining the seam.'),
            ('At first, the two stones looked almost identical.', 'Close view of two tightly laid courses of clean, freshly quarried pale marble blocks of the Washington Monument in the 1880s. Matching pale tones, oblique late afternoon light.'),
            ('Then wind and rain weathered them differently.', 'Compare the original pale surfaces with the weathered transition today.'),
            ('Look between the two colors. There’s a third kind of marble.', 'Close-up of the construction junction of the Washington Monument today. Show two main areas of slightly different pale marble separated by a narrow course of intermediate tone in the middle. No painted markings.'),
            ('Now you can see exactly where the money ran out.', 'Return to the complete obelisk with the change in stone visible.'),
        ]),
    'soda-bubbles': (
        'Why One Soda Can Sprays and Another Just Hisses',
        'Two cans open. Look inside the one that sprays to see what shaking changed.',
        '#Carbonation', '#EverydayScience',
        [
            ('Same soda. One erupts.', 'Freeze a golden fountain of soda bursting from the lifted tab of a plain silver can at the instant it opens. Bright amber beads and foam against a dark petrol background. Close, dramatic rim light. No labels.'),
            ('Shaking left tiny bubbles clinging to the can’s walls.', 'Scientific macro cutaway through amber soda showing pinhead gas bubbles attached to the silvery inner wall of an aluminum can beneath the liquid surface. Warm highlights against dark teal.'),
            ('Those little pockets of gas started the whole spray.', 'Compare the tiny trapped bubbles with the burst at the rim.'),
            ('Inside the sealed can, pressure keeps them small.', 'Side cutaway of a sealed silver aluminum soda can showing a closed ring pull, a narrow air gap and amber liquid with tiny attached bubbles on the wall. No jets or spray.'),
            ('The tab opens. Pressure drops. Those bubbles swell.', 'Show the pull tab lifting as the bubbles grow in the cutaway.'),
            ('More carbon dioxide escapes the liquid and fills those bubbles.', 'Extreme close-up of transparent gas bubbles growing together just beneath the surface of amber soda. Golden reflections, silvery interior of a can.'),
            ('Now the expanding bubbles crowd the liquid upward.', 'Compare a cluster of bubbles under the surface with the foam at the opening.'),
            ('The only way out is through that tiny opening.', 'Very low macro angle close to the silver rim of an open soda can. Froth spills through the tab opening, droplets frozen in the air. Unbranded.'),
            ('The bubbles push the soda right out with them.', 'Return to the jet of soda and find the bubbles in the spray.'),
        ]),
    'goosebumps': (
        'The Tiny Muscle Behind Every Goosebump',
        'Watch one hair rise in the cold. The little bump underneath it is the clue.',
        '#Goosebumps', '#HumanBody',
        [
            ('Each goosebump hides a muscle.', 'Extreme side-lit macro of a healthy adult forearm in cool daylight. One upright fine hair and the small raised bump at its base in centered crisp focus. A field of other goosebumps recedes softly.'),
            ('When you get cold, it pulls one hair upright.', 'Clean educational skin cross-section centered on a single angled hair follicle, a tiny oblique arrector pili muscle attached to the follicle, and an upright hair. No cut, labels or arrows.'),
            ('Look where that hair comes through your skin.', 'Compare the upright hair at the surface with the same follicle underneath.'),
            ('The muscle attaches to the side of the follicle.', 'Detailed scientific macro of the small oblique arrector pili muscle extending from one tilted hair follicle to the upper dermis. Intact healthy skin, clean educational illustration.'),
            ('The muscle contracts. The hair stands up, lifting the skin.', 'Animate the hair rotating up as the follicle pulls the skin into a bump.'),
            ('On a furry animal, that lifts an entire coat.', 'Close side profile of dense winter fur on a wild fox standing in a snowy field, guard hairs raised, warm rim lighting along its back.'),
            ('Air trapped in the fur helps keep it warm.', 'Show the air spaces in lifted fur beside sparse human arm hair.'),
            ('Your arm has far less hair to trap that air.', 'Tight side view of fine, sparse hairs standing on a healthy adult forearm against a soft blue background. Strong rim light.'),
            ('You can still see the pull in every bump.', 'Return to the original bump with the upright hair in close focus.'),
        ]),
    'sailing-rocks': (
        'How Rocks Leave Matching Tracks in Death Valley',
        'Two rocks leave parallel tracks across a dry lake bed. A winter observation revealed what pushed them together.',
        '#DeathValley', '#Geology',
        [
            ('These rocks moved in sync.', 'High oblique aerial view at Racetrack Playa, Death Valley. Two isolated dark rocks at the near ends of separate long, parallel furrows in pale cracked mud. Both tracks curve gently in the same direction. No footprints, people, cars or tire marks.'),
            ('In Death Valley, one ice sheet can push them together.', 'Winter reconstruction at Racetrack Playa, Death Valley. A single thin translucent ice sheet in a shallow pond touches two dark stones on soft mud. Both protrude above the water. Empty hills behind.'),
            ('The dry lake bed hides a clue about winter.', 'Compare the two dry trails with the single floating sheet touching both stones.'),
            ('A shallow winter pond freezes. Then sunlight cracks the ice.', 'Low dawn view of protruding stones in a thin glassy frozen pond at Racetrack Playa. Desert hills, cold blue light. No deep snow or glaciers.'),
            ('A breeze pushes broken ice against the rocks.', 'Animate floating ice pressing sideways against the stone, then sliding it across soft mud.'),
            ('They creep just a few meters a minute.', 'Side view of a dark rock protruding through shallow water. A thin floating edge of broken ice touches its side. A fresh furrow cuts into soft mud beneath clear water.'),
            ('Each stone cuts a groove through the mud.', 'Compare a groove forming underwater to the long parallel trails left in dry mud.'),
            ('The water dries up. The grooves stay behind.', 'Low view down two long parallel tracks on the dry floor of Racetrack Playa. Each ends at a separate dark rock in the middle distance. No vehicle tracks.'),
            ('Now follow those two tracks. They run side by side.', 'Return to the paired arcs in the dry lake bed.'),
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
