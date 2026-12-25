"""Bounded retries for the existing free Fish Audio voice only."""
import time

import requests


def _rejection(response):
    # Return fixed labels only. Responses may echo the script or credentials.
    try:
        body = response.json()
    except ValueError:
        body = {}
    parts = [response.headers.get('x-fish-error-code', '')]
    if isinstance(body, dict):
        parts.extend(body.get(k, '') for k in ('reason', 'code', 'message', 'detail', 'error', 'errors'))
    detail = ' '.join(map(str, parts)).lower()
    if any(x in detail for x in ('moderation', 'policy', 'safety', 'unsafe', 'prohibited',
                                 'content_filter', 'blocked', 'restricted')):
        return 'content-policy'
    if any(x in detail for x in ('permission', 'api key', 'api_key', 'scope', 'unauthorized',
                                 'insufficient', 'balance', 'quota', 'rate_limit', 'credit')):
        return 'account'
    if any(x in detail for x in ('reference not found', 'reference_not_found', 'invalid_reference',
                                 'model_not_found', 'voice not found', 'voice_not_found')):
        return 'voice-or-model'
    for field in ('prosody', 'mp3_bitrate', 'normalize', 'invalid_text', 'text_too_long'):
        if field in detail:
            return field
    return 'unspecified'


def request_voice(url, *, plain_text=None, **kwargs):
    if kwargs['headers'].get('model') != 's3-pro-free':
        raise ValueError('Only the free voice model is allowed')
    simplified = False
    for attempt in range(3):
        wait = 2 ** (attempt + 1)
        try:
            response = requests.post(url, **kwargs)
        except requests.exceptions.SSLError:
            raise
        except requests.ConnectionError:
            if attempt == 2:
                raise RuntimeError('Fish Audio connection unavailable') from None
        else:
            if response.ok:
                if simplified:
                    print('Fish Audio accepted plain narration with the same voice and free model.', flush=True)
                return response
            code = response.status_code
            if code in (400, 422):
                reason = _rejection(response)
                payload = kwargs.get('json') or {}
                if (reason in ('content-policy', 'account', 'voice-or-model') or simplified
                        or attempt == 2 or not plain_text or not payload.get('reference_id')):
                    raise RuntimeError(f'Fish Audio HTTP {code} ({reason})')
                # One correction inside the existing request limit. Preserve the
                # original words and narrator, omit only optional voice controls.
                kwargs['json'] = {'reference_id': payload['reference_id'],
                                  'format': 'mp3', 'text': plain_text}
                simplified = True
                print(f'Fish Audio HTTP {code} ({reason}). Retrying without voice controls.', flush=True)
                continue
            if attempt == 2 or (code != 429 and not 500 <= code < 600):
                raise RuntimeError(f'Fish Audio HTTP {code}')
            retry = response.headers.get('Retry-After', '')
            if retry.isdigit():
                if int(retry) > 60:
                    raise RuntimeError('Fish Audio requested a longer cooldown')
                wait = max(wait, int(retry))
        time.sleep(wait)
