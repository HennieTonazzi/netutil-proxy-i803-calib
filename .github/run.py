#!/usr/bin/env python3
import json, base64, subprocess, os, time, hmac, hashlib

tasks = json.load(open('tasks.json'))['tasks']
print("###RESULT_START###", flush=True)

def now_ms():
    return int(time.time() * 1000)

for t in tasks:
    sl = float(t.get('sleep_before') or 0)
    if sl > 0:
        time.sleep(sl)
    ts = now_ms()
    def rnow(s):
        return s.replace("{{NOW_MS}}", str(ts)).replace("{{NOW_S}}", str(ts // 1000))
    headers = {}
    for k, v in (t.get('headers') or {}).items():
        headers[str(k)] = rnow(str(v))
    for sg in (t.get('sign') or []):
        sec = sg.get('secret') or ''
        msg = rnow(sg.get('msg') or '')
        d = hmac.new(sec.encode(), msg.encode(), hashlib.sha256).hexdigest()
        headers[str(sg['header'])] = d
    hdr_p, body_p = '/tmp/h', '/tmp/b'
    for p in (hdr_p, body_p):
        if os.path.exists(p):
            os.remove(p)
    cmd = ['curl', '-sS', '--max-time', '30', '-D', hdr_p, '-o', body_p,
           '-X', str(t.get('method', 'GET'))]
    for k, v in headers.items():
        cmd += ['-H', k + ': ' + v]
    cmd.append(t['url'])
    t0 = int(time.time() * 1000)
    r = subprocess.run(cmd, capture_output=True, text=True)
    t1 = int(time.time() * 1000)
    hdr = open(hdr_p, 'rb').read() if os.path.exists(hdr_p) else b''
    bd = open(body_p, 'rb').read() if os.path.exists(body_p) else b''
    rec = {'id': t.get('id'), 'ts': ts, 't0_ms': t0, 't1_ms': t1,
           'err': r.stderr[-300:],
           'status': hdr.split(b'\n')[0].decode('latin1', 'replace').strip(),
           'body_b64': base64.b64encode(bd).decode(), 'body_len': len(bd),
           'sent_headers': headers}
    print('@@@TASK@@@' + json.dumps(rec), flush=True)
    time.sleep(float(t.get('sleep_after') or 0.3))
print("###RESULT_END###", flush=True)
