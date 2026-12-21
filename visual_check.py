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
    # Reserve each approved shot for its own beat. Distribute insert sources
    # evenly, avoiding both neighbors and returning to the opening for the loop.
    if len(set(accepted))<3: raise ValueError('Need three approved frames')
    use={}
    for i in range(1,count+1):
        if i in accepted:
            use[i]=i
            continue
        options=set(accepted)-{use.get(i-1),i+1}
        use[i]=min(options,key=lambda n: (list(use.values()).count(n),abs(i-n),n))
    if count not in accepted and use[1]!=use[count-1]:
        use[count]=use[1]
    return use
