import json,os,sys
q=json.load(open(os.path.join(os.path.dirname(__file__),'queue.json'),encoding='utf-8'))
for c,p in q:
    if not os.path.exists(os.path.join(os.path.dirname(__file__),c+'.jpg')):
        print(c); print(p); break
