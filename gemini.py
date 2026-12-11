"""Small text-only client for Gemini and locally hosted Gemma."""
import argparse
import hashlib
import json
import os
import re
import sys
import urllib.request
import urllib.error
from pathlib import Path

LOCAL_URL = 'http://127.0.0.1:11434'
CACHE = Path.home() / '.gemini-quota-kit' / 'cache'


def post(url, body, headers=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json', **(headers or {})}, method='POST')
    with urllib.request.urlopen(req, timeout=120) as response:
        return json.load(response)


def cloud(prompt, model, key, max_tokens):
    model = model.removeprefix('models/')
    if not re.fullmatch(r'[A-Za-z0-9_.-]+', model):
        raise ValueError('Invalid Gemini model name')
    result = post(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',
                  {'contents': [{'parts': [{'text': prompt}]}],
                   'generationConfig': {'maxOutputTokens': max_tokens}},
                  {'x-goog-api-key': key})
    candidates = result.get('candidates', [])
    if not candidates:
        raise ValueError('Gemini returned no candidates; inspect your request or safety settings.')
    candidate = candidates[0]
    text = ''.join(p.get('text', '') for p in candidate.get('content', {}).get('parts', []) if not p.get('thought'))
    if not text:
        raise ValueError('Gemini returned no visible text.')
    return text, result.get('usageMetadata', {}), candidate.get('finishReason')


def local(prompt, model, max_tokens):
    if model.lower().endswith(('-cloud', ':cloud')):
        raise ValueError('Choose a locally installed model, not a cloud tag.')
    result = post(LOCAL_URL + '/api/generate', {'model': model, 'prompt': prompt,
                  'stream': False, 'options': {'num_predict': max_tokens}})
    return result['response'], {k: result[k] for k in ('prompt_eval_count', 'eval_count') if k in result}, result.get('done_reason')


def run(prompt, model, key, local_model, max_tokens, mode, fallback=False, cache=False):
    if mode == 'local':
        return 'local', *local(prompt, local_model, max_tokens)
    if not key or not model:
        raise ValueError('Set GEMINI_API_KEY and GEMINI_MODEL, or use --local.')
    path = CACHE / (hashlib.sha256(json.dumps([model, max_tokens, prompt]).encode()).hexdigest() + '.json')
    if cache and path.exists():
        return 'cache', json.loads(path.read_text(encoding='utf-8'))['text'], {}, 'cached'
    try:
        answer, usage, finish = cloud(prompt, model, key, max_tokens)
    except urllib.error.HTTPError as exc:
        if not fallback or exc.code not in (429, 503):
            raise
        print(f'Gemini HTTP {exc.code}; switching to local model {local_model}.', file=sys.stderr)
        return 'local', *local(prompt, local_model, max_tokens)
    if cache and finish == 'STOP':
        CACHE.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump({'text': answer}, f)
    return 'gemini', answer, usage, finish


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('prompt')
    p.add_argument('--model', default=os.getenv('GEMINI_MODEL'))
    p.add_argument('--local-model', default='gemma4:e4b')
    p.add_argument('--max-tokens', type=int, default=2048)
    p.add_argument('--local', action='store_true', help='Do not contact Gemini')
    p.add_argument('--fallback', action='store_true', help='Use local Gemma on cloud HTTP 429 or 503')
    p.add_argument('--cache', action='store_true', help='Opt in to storing successful cloud answers on disk')
    a = p.parse_args()
    if a.max_tokens < 1:
        p.error('--max-tokens must be positive')
    try:
        provider, answer, usage, finish = run(a.prompt, a.model, os.getenv('GEMINI_API_KEY'), a.local_model,
                                             a.max_tokens, 'local' if a.local else 'cloud', a.fallback, a.cache)
    except (ValueError, OSError, KeyError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    print(answer)
    print(json.dumps({'provider': provider, 'usage': usage, 'finish': finish}), file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main())
