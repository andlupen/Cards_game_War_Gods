"""pz_step.py [pick ID n] [dl ID oig...] [next ID] — крок конвеєра артів ПЗ; next друкує промт у JS-лапках."""
import json, os, sys, subprocess
D = os.path.dirname(os.path.abspath(__file__)); a = sys.argv[1:]
q = json.load(open(os.path.join(D, 'queue_pz.json'), encoding='utf8')); q.update(json.load(open(os.path.join(D, 'queue_kal.json'), encoding='utf8')))
while a:
    cmd = a.pop(0)
    if cmd == 'pick':
        subprocess.run([sys.executable, os.path.join(D, 'bing_dl.py'), 'pick', a.pop(0), a.pop(0)])
    elif cmd == 'dl':
        cid = a.pop(0); ids = []
        while a and a[0].startswith('OIG'): ids.append(a.pop(0))
        subprocess.run([sys.executable, os.path.join(D, 'bing_dl.py'), 'dl', cid] + ids[:4])
    elif cmd == 'next':
        print(json.dumps(q[a.pop(0)], ensure_ascii=True).replace("'", "\'"))
