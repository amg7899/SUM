#!/usr/bin/env python3
"""Generate one video part from a start frame, an end frame and a prompt.

  gen.py probe                         free: does the key reach Vertex AI (Veo)?
  gen.py veo  START END PROMPT OUT     Veo 3.1 on Vertex AI (Cloud billing)
  gen.py omni START END PROMPT OUT     Gemini Omni 1.2 Flash (AI Studio Prepay)
  options: --seconds N (veo: 4, 6 or 8; omni: 3-10 with an end frame)
           --model NAME, --resolution 720p|1080p, --seed N

veo and omni are PAID runs: state the cost and get the client's OK first
(see ../README.md). The key is read from GEMINI_API_KEY, sent in the
x-goog-api-key header and never printed.
"""
import argparse, base64, json, os, sys, time, urllib.error, urllib.request

PROJECT = '592934678516'
VERTEX = ('https://us-central1-aiplatform.googleapis.com/v1/projects/%s/locations/'
          'us-central1/publishers/google/models/' % PROJECT)
GEMINI = 'https://generativelanguage.googleapis.com/v1beta/'
NEGATIVE = ('camera movement, zoom, pan, shake, cuts, morphing, warping, flicker, '
            'jerky or sudden motion, fast motion, slow motion, time-lapse, text, '
            'subtitles, watermark, open doors or hatches, cables on the ground')


def call(method, url, body=None, raw=False):
    key = os.environ.get('GEMINI_API_KEY')
    if not key:
        sys.exit('GEMINI_API_KEY is not set: ask the client, never look elsewhere.')
    data = json.dumps(body).encode() if body is not None else None
    rq = urllib.request.Request(url, data=data, method=method, headers={
        'x-goog-api-key': key, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(rq, timeout=600) as r:
            out = r.read()
            return r.status, out if raw else json.loads(out or b'{}')
    except urllib.error.HTTPError as e:
        out = e.read()
        try:
            return e.code, json.loads(out)
        except ValueError:
            return e.code, {'error': out[:300].decode('utf8', 'replace')}


def b64(path):
    return base64.b64encode(open(path, 'rb').read()).decode()


def fail(status, js):
    err = js.get('error', js)
    sys.exit('HTTP %s: %s' % (status, json.dumps(err)[:600]))


def veo(a):
    model = a.model or 'veo-3.1-generate-001'
    body = {'instances': [{
        'prompt': open(a.prompt).read().strip(),
        'image': {'bytesBase64Encoded': b64(a.start), 'mimeType': 'image/jpeg'},
        'lastFrame': {'bytesBase64Encoded': b64(a.end), 'mimeType': 'image/jpeg'}}],
        'parameters': {'aspectRatio': '16:9', 'durationSeconds': a.seconds or 6,
                       'resolution': a.resolution, 'generateAudio': False,
                       'sampleCount': 1, 'negativePrompt': NEGATIVE,
                       'personGeneration': 'allow_adult'}}
    if a.seed is not None:
        body['parameters']['seed'] = a.seed
    st, js = call('POST', VERTEX + model + ':predictLongRunning', body)
    if st != 200:
        fail(st, js)
    op = js['name']
    print('operation', op.rsplit('/', 1)[-1], flush=True)
    while True:
        time.sleep(15)
        st, js = call('POST', VERTEX + model + ':fetchPredictOperation',
                      {'operationName': op})
        if st != 200:
            fail(st, js)
        if js.get('done'):
            break
        print('.', end='', flush=True)
    if 'error' in js:
        fail('operation', js)
    res = js.get('response', {})
    vids = res.get('videos', [])
    if not vids:
        sys.exit('no video: ' + json.dumps(res)[:600])
    for i, v in enumerate(vids):
        out = a.out if i == 0 else a.out.replace('.mp4', '-%d.mp4' % (i + 1))
        open(out, 'wb').write(base64.b64decode(v['bytesBase64Encoded']))
        print('\nsaved', out)


def omni(a):
    text = ('Use the first image as the starting frame and the second image as '
            'the ending frame.\n\n' + open(a.prompt).read().strip())
    img = lambda p: {'type': 'image', 'mime_type': 'image/jpeg', 'data': b64(p)}
    body = {'model': a.model or 'gemini-omni-1.2-flash', 'background': True,
            'input': [img(a.start), img(a.end), {'type': 'text', 'text': text}],
            'response_format': {'type': 'video', 'aspect_ratio': '16:9',
                                'duration': '%ds' % (a.seconds or 6),
                                'resolution': a.resolution, 'delivery': 'uri'}}
    if a.seed is not None:
        body['generation_config'] = {'seed': a.seed}
    st, js = call('POST', GEMINI + 'interactions', body)
    while st == 200 and js.get('status') in ('in_progress', 'queued'):
        time.sleep(15)
        print('.', end='', flush=True)
        st, js = call('GET', GEMINI + 'interactions/' + js['id'])
    if st != 200 or js.get('status') != 'completed':
        fail(st, js)
    video = None
    for step in js.get('steps', []):
        for part in step.get('content', []) or []:
            if part.get('type') == 'video':
                video = part
    if not video:
        sys.exit('no video in the result')
    if video.get('data'):
        data = base64.b64decode(video['data'])
    else:
        name = video['uri'].split('files/')[1].split(':')[0].split('?')[0]
        st, data = call('GET', GEMINI + 'files/%s:download?alt=media' % name, raw=True)
        if st != 200:
            fail(st, data)
    open(a.out, 'wb').write(data)
    print('\nsaved', a.out, '| usage', json.dumps(js.get('usage', {}))[:400])


def probe(a):
    st, js = call('POST', VERTEX + 'veo-3.1-generate-001:predictLongRunning',
                  {'instances': []})
    err = js.get('error', {})
    reason = [d.get('reason') for d in err.get('details', []) if d.get('reason')]
    print('HTTP', st, err.get('status'), reason, (err.get('message') or '')[:200])
    print('Vertex reachable with the key' if st == 400 else
          'still blocked: the key needs Vertex AI API in its API restrictions'
          if 'API_KEY_SERVICE_BLOCKED' in reason else 'see above')


p = argparse.ArgumentParser()
p.add_argument('mode', choices=['probe', 'veo', 'omni'])
p.add_argument('start', nargs='?'); p.add_argument('end', nargs='?')
p.add_argument('prompt', nargs='?'); p.add_argument('out', nargs='?')
p.add_argument('--seconds', type=int); p.add_argument('--model')
p.add_argument('--resolution', default='1080p'); p.add_argument('--seed', type=int)
a = p.parse_args()
if a.mode != 'probe' and not all([a.start, a.end, a.prompt, a.out]):
    p.error('veo and omni need START END PROMPT OUT')
{'probe': probe, 'veo': veo, 'omni': omni}[a.mode](a)
