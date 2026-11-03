#!/usr/bin/env python3
"""kie text-to-image with a choice of model. usage: kgen.py <model> <out> <aspect> <res> <prompt>
models: gpt (gpt-image-2-5-flare), nb (nano-banana-2-1), sd (seedream/5-flash). Prints credits used."""
import json, os, sys, time, urllib.request
K = os.environ['KIE_API_KEY']
def call(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
        headers={'Authorization': 'Bearer ' + K, 'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(req, timeout=120))
m, out, aspect, res, prompt = sys.argv[1:6]
if m == 'gpt': model, inp = 'gpt-image-2-5-flare-text-to-image', {'prompt': prompt, 'aspect_ratio': aspect, 'resolution': res}
elif m == 'nb': model, inp = 'nano-banana-2-1', {'prompt': prompt, 'aspect_ratio': aspect, 'resolution': res, 'output_format': 'png'}
elif m == 'sd': model, inp = 'seedream/5-flash-text-to-image', {'prompt': prompt, 'aspect_ratio': aspect, 'size': res, 'output_format': 'png'}
else: sys.exit('model?')
r = call('https://api.kie.ai/api/v1/jobs/createTask', {'model': model, 'input': inp})
if r['code'] != 200: sys.exit(f'create failed: {r}')
tid = r['data']['taskId']; t0 = time.time()
while True:
    time.sleep(4)
    try: d = call('https://api.kie.ai/api/v1/jobs/recordInfo?taskId=' + tid)['data']
    except Exception: continue
    if d['state'] == 'success':
        urllib.request.urlretrieve(d['response']['resultUrls'][0], out); print(out, 'credits', d.get('creditsConsumed')); break
    if d['state'] == 'fail': sys.exit(f"fail {d['failMsg']}")
    if time.time() - t0 > 600: sys.exit('timeout')
