"""Reserve a validated topic in Git before making a public upload."""
import json
import os
from pathlib import Path
import subprocess
import sys

from episodes import KEEP, choose_fact
from release_clock import delivery, parse, target
from generate_short import HISTORY, load_history

LEDGER = Path('.github/factshock_uploads.json')
OUTPUT = Path('output')


def exact_time(slot, publish_at):
    try:
        return parse(publish_at) == target(slot)
    except (AttributeError, TypeError, ValueError):
        return False


def read_ledger():
    if not LEDGER.exists():
        return {}
    records = json.loads(LEDGER.read_text())
    if not isinstance(records, dict) or any(
        not isinstance(row, dict) or row.get('status') not in ('pending', 'uploaded', 'scheduled')
        or not row.get('topic') or not row.get('slot')
        or (row['status'] != 'pending' and not row.get('video_id'))
        or (row['status'] == 'scheduled' and not exact_time(row['slot'], row.get('publish_at')))
        for row in records.values()
    ):
        raise RuntimeError('Invalid publication ledger. Review before proceeding.')
    return records


def available(records, run, slot):
    planned = os.getenv('PLANNED_RELEASE')
    if planned:
        if planned != slot:
            raise RuntimeError('Release key mismatch')
        delivery('public')  # Reject expired jobs before generating or reserving a topic.
    if not HISTORY.is_file():
        raise RuntimeError('Missing topic history')
    if not run or not slot or run in records or any(r['slot'] == slot for r in records.values()):
        raise RuntimeError('Already reserved. Verify the existing YouTube receipt.')
    history = load_history()
    topic = choose_fact(history)['id']
    if any(r['topic'] == topic and r['status'] == 'pending' for r in records.values()):
        raise RuntimeError('Unconfirmed upload for this topic. Review YouTube Studio.')
    return history, topic


def reserve(records, run, slot):
    history, topic = available(records, run, slot)
    expected = (history + [topic])[-KEEP:]
    if (json.loads((OUTPUT / 'fact_check.json').read_text())['id'] != topic or
            json.loads((OUTPUT / 'next_fact_history.json').read_text()) != expected):
        raise RuntimeError('Topic or history changed since rendering')
    records[run] = dict(status='pending', slot=slot, topic=topic)
    HISTORY.write_text(json.dumps(expected, ensure_ascii=False, indent=2) + '\n')


def confirm(records, run, slot):
    entry = records.get(run, {})
    video = (OUTPUT / 'uploaded_id.txt').read_text().strip()
    if (not video or entry.get('status') != 'pending' or entry.get('slot') != slot
            or entry.get('topic') != json.loads((OUTPUT / 'fact_check.json').read_text())['id']):
        raise RuntimeError('Receipt mismatch. Check YouTube Studio. Do not upload again.')
    receipt = json.loads((OUTPUT / 'delivery.json').read_text())
    if (receipt.get('verified') is not True or receipt.get('video_id') != video
            or receipt.get('slot') != slot):
        raise RuntimeError('Unverified or mismatched receipt. Keep reservation pending.')
    if receipt.get('privacy') == 'private' and exact_time(slot, receipt.get('publish_at')):
        entry.update(status='scheduled', video_id=video, publish_at=receipt['publish_at'])
    elif receipt.get('privacy') == 'public':
        entry.update(status='uploaded', video_id=video)
    else:
        raise RuntimeError('Unconfirmed YouTube release. Keep reservation pending.')


def publish_record(stage):
    files = [str(LEDGER), str(HISTORY)] if stage == 'reserve' else [str(LEDGER)]
    subprocess.run(['git', 'add', '--', *files], check=True)
    subprocess.run(['git', '-c', 'user.name=github-actions[bot]', '-c',
                    'user.email=41898282+github-actions[bot]@users.noreply.github.com',
                    'commit', '--only', '-m', f'FactShock {stage} upload record', '--', *files], check=True)
    # A lost response or a no-op push must never authorize an upload.
    result = subprocess.run(['git', 'push', '--porcelain', 'origin', 'HEAD:refs/heads/main'],
                            check=True, capture_output=True, text=True)
    if not any(line.startswith(' \t') and ':refs/heads/main\t' in line
               for line in result.stdout.splitlines()):
        raise RuntimeError('No confirmed fast-forward. Verify the ledger before continuing.')


def main(stage):
    if os.environ['GITHUB_REF'] != 'refs/heads/main':
        raise RuntimeError('Production ledger requires the default branch')
    run = os.environ['GITHUB_RUN_ID']
    slot = os.getenv('RELEASE_SLOT') or 'manual-' + run
    records = read_ledger()
    if stage == 'check':
        available(records, run, slot)
        return
    {'reserve': reserve, 'confirm': confirm}[stage](records, run, slot)
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    LEDGER.write_text(json.dumps(records, indent=2, sort_keys=True) + '\n')
    publish_record(stage)


if __name__ == '__main__':
    main(sys.argv[1])
