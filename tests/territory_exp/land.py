"""Симуляція місяця на карті «Війни за землі»: стара (OLD) і нова (NEW) версії правил з TERRITORY.md.
python tests/territory_exp/land.py"""
import random,statistics as st,sys
D=[(1,0),(0,1),(-1,1),(-1,0),(0,-1),(1,-1)]
def nb(h): return [(h[0]+a,h[1]+b) for a,b in D]
def dist(a,b=(0,0)): x,y=a[0]-b[0],a[1]-b[1]; return max(abs(x),abs(y),abs(x+y))
def disk(r): return [(q,s) for q in range(-r,r+1) for s in range(-r,r+1) if abs(q+s)<=r]
win=lambda a,b:1/(1+10**((b-a)/400))
BOT=0; FORT=35   # рейтинг гарнізону відносно середнього гравця; рівень стін у пунктах
def season(seed,new,N=40,days=28):
    R=random.Random(seed); r=2
    while len(disk(r))<(max(127,14*N) if new else 7.6*N): r+=1
    T=disk(r); S=set(T); own={}; home=set(); fort={}; hot={}
    caps=[]
    for h in sorted(T,key=lambda h:(-dist(h),R.random())):
        if len(caps)<N and dist(h)<r and all(dist(h,c)>=3 for c in caps): caps.append(h)
    if len(caps)<N:
        caps=[]; 
        for h in sorted(T,key=lambda h:R.random()):
            if len(caps)<N and all(dist(h,c)>=2 for c in caps): caps.append(h)
    n=len(caps)
    for i,c in enumerate(caps):
        for h in [c]+nb(c):
            if h in S and h not in own: own[h]=i; home.add(h) if new or h==c else None
    sk=[R.gauss(0,150) for _ in range(n)]
    act=[R.choices([0,1,2],[.4,.4,.2])[0] for _ in range(n)]
    bat=cap=0; orders=[2]*n; pvp=0; lostlog=[0]*n
    for d in range(days):
        lost=[0]*n; order=list(range(n)); R.shuffle(order)
        for i in order:
            orders[i]=min(4,orders[i]+2)
            if R.random()>[.33,.8,1][act[i]]: continue
            left=[2,4,9][act[i]]; hit={}
            while left>0:
                if new and orders[i]<=0: break
                c=set()
                for h,o in own.items():
                    if o==i:
                        for x in nb(h):
                            if x in S and own.get(x)!=i: c.add(x)
                ok=[]
                for x in c:
                    o=own.get(x)
                    if o is None: ok.append(x); continue
                    if x in home or lost[o]>=2 or hit.get(o,0)>=3 or sk[o]<sk[i]-200: continue
                    ok.append(x)
                if not ok: break
                x=R.choice(ok); o=own.get(x); f=fort.get(x,0)
                if new:
                    orders[i]-=1; w=l=0; need=1 if o is None or hot.get(x,(None,-9))==(i,d) else 2
                    lose=2
                    while w<need and l<lose and left>0:
                        left-=1; bat+=1
                        foe=-150+300*(1-dist(x)/r) if o is None else BOT+FORT*f
                        if R.random()<win(sk[i],foe): w+=1
                        else: l+=1
                    done=w>=need
                else:
                    need=2+f; w=0
                    while w<need:            # розпочату серію дограємо, навіть якщо сьогоднішній час вийшов
                        left-=1; bat+=1
                        if R.random()<win(sk[i],BOT): w+=1
                        else: fort[x]=min(2,fort.get(x,0)+1); break
                    done=w>=need
                if o is not None: hit[o]=hit.get(o,0)+1
                if done:
                    cap+=1; own[x]=i; fort[x]=0
                    if o is not None: lost[o]+=1; pvp+=1; lostlog[o]+=1; hot[x]=(o,d+1)
    cnt=[sum(1 for o in own.values() if o==i) for i in range(n)]
    s=sorted(cnt,reverse=True)
    return dict(bat_per_cap=bat/max(cap,1),top10=sum(s[:n//10])/sum(s),mx=s[0],med=st.median(s),mn=s[-1],wild=1-len(own)/len(T),pvp=pvp/max(cap,1),
      light=st.mean([c for c,a in zip(cnt,act) if a==0] or [0]),mid=st.mean([c for c,a in zip(cnt,act) if a==1] or [0]),heavy=st.mean([c for c,a in zip(cnt,act) if a==2] or [0]),tiles=len(T),n=n)
for N in (4,14,40):
  for new in (False,True):
    r=[season(k,new,N) for k in range(60)]
    print(N,'NEW' if new else 'OLD',{k:round(st.mean(x[k] for x in r),2) for k in r[0]})
