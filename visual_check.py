"""Screen generated stills before rendering and limit repeats in the edit."""
import base64
import json
import subprocess


def review(client, model, out, scene_ids, prompts, fact):
    content = [{'type': 'input_text', 'text': (
        'You are checking a science short for mismatched AI visuals. '
        'Review the indexed thumbnails independently. A macro shot may show only a detail. '
        'Reject an unrelated subject, the wrong animal, a different landmark or incompatible '
        'architecture, a misleading diagram, a collage or very obvious visual errors. '
        'Allow small variations of angle or lighting and historical reenactments. '
        'Reply as JSON {"accepted":[integer scene IDs], "reasons":{"rejected ID":"reason"}}. '
        'Topic notes: ' + fact['fact'])}]
    for i in scene_ids:
        small = subprocess.check_output([
            'ffmpeg', '-v', 'error', '-i', str(out / f'scene_{i:02}.png'),
            '-vf', 'scale=336:-2', '-frames:v', '1', '-f', 'image2pipe', '-c:v', 'mjpeg', '-'])
        content += [
            {'type': 'input_text', 'text': f'Image {i} should show {prompts[i-1][:400]}'},
            {'type': 'input_image', 'detail': 'low',
             'image_url': 'data:image/jpeg;base64,' + base64.b64encode(small).decode('ascii')}]
    result = client.responses.create(
        model=model, input=[{'role': 'user', 'content': content}],
        text={'format': {'type': 'json_object'}}, max_output_tokens=600)
    data = json.loads(result.output_text)
    if not isinstance(data.get('accepted'), list):
        raise RuntimeError('Image review incomplete')
    accepted = {int(i) for i in data['accepted'] if str(i).isdigit()} & set(scene_ids)
    if len(accepted) < 3:
        raise RuntimeError('Fewer than three relevant images. No upload.')
    return sorted(accepted), data.get('reasons', {})


def edit_map(accepted, count, pilot=False):
    # Bring the opening image back after the reveal, never on consecutive beats.
    options = {
        1: [2, 3], 2: [1, 5], 3: [1, 6], 4: [1, 6, 2],
        5: [3, 2], 6: [3, 2, 1], 7: [5, 2, 6], 8: [1, 3], 9: [2, 1, 3],
    }
    if pilot:
        options[4] = [6, 1, 2]
    use = {}
    for i in range(1, count+1):
        if i in accepted:
            use[i] = i
            continue
        avoid = {use.get(i-1), i+1}
        choices = options[i] + sorted(accepted, key=lambda n: abs(i-n))
        use[i] = next(n for n in choices if n in accepted and n not in avoid)
    return use
