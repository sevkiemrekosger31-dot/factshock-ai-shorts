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
Use a short curious title under 65 characters that names the subject and hides the answer.
Two short sentences in description. Three relevant English hashtags including #Shorts.
Write exactly {SCENES} scenes, each with two plain strings: narration and visual.
Aim for {target} words total including the questions. Write numbers as spoken words. Use contractions and varied rhythm.
{opening}
First frame shows the strange detail immediately. Scene two identifies it in context.
Then give one clue at a time. Show what changes, the mechanism behind it, then the consequence.
Beats 1 and 2 must hook with an observation, then an unexpected change. Never restate the opener. Beat 3 invites a specific prediction. Beats 4 and 5 show the crucial mechanism. Beat 6 changes exactly one condition. Beat 7 shows its consequence. Beat 8 reveals the answer with one concrete observation. Beat 9 asks which visible clue gave it away, or makes the first shot worth watching again. Avoid broad questions about other planets, animals, etc. Every beat must add information, not paraphrase a previous beat.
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
