# -*- coding: utf-8 -*-
"""dl ID oig1 oig2 ... -> art_bing/_tmp/ID_n.jpg + _sheet.jpg ;  pick ID n -> art_bing/ID.jpg"""
import os, sys, shutil, urllib.request
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__)); T = os.path.join(D, '_tmp')
cmd, cid = sys.argv[1], sys.argv[2]
if cmd == 'dl':
    shutil.rmtree(T, ignore_errors=True); os.makedirs(T)
    ims = []
    for n, oid in enumerate(sys.argv[3:], 1):
        req = urllib.request.Request(f'https://th.bing.com/th/id/{oid}?pid=ImgGn', headers={'User-Agent': 'Mozilla/5.0'})
        p = os.path.join(T, f'{cid}_{n}.jpg'); open(p, 'wb').write(urllib.request.urlopen(req, timeout=60).read())
        ims.append(Image.open(p).convert('RGB'))
    s = Image.new('RGB', (1248, 832))
    for k, im in enumerate(ims[:4]):
        s.paste(im.resize((624, 416)), ((k % 2) * 624, (k // 2) * 416))
    s.save(os.path.join(T, '_sheet.jpg'), quality=80); s.resize((832, 555)).save(os.path.join(T, '_s.jpg'), quality=80); print('ok', len(ims), ims[0].size)
    if len(ims) == 1: shutil.copy(os.path.join(T, f'{cid}_1.jpg'), os.path.join(D, cid + '.jpg')); print('auto-picked', cid)
else:
    shutil.copy(os.path.join(T, f'{cid}_{sys.argv[3]}.jpg'), os.path.join(D, cid + '.jpg')); print('picked', cid)
