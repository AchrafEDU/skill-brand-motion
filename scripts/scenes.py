"""المشاهد. كل مشهد دالة تستقبل c (السياق) وترجع دالة رسم draw(t) -> صورة 1080×1920.

c.s, c.e  بداية المشهد ونهايته بالثواني      c.g  مجموعات الأسطر      c.L  كل الأسطر ورا بعض
c.o  خيارات المشهد من الستوريبورد              c.prev(t)  آخر صورة من المشهد السابق
السطر: .text النص  .key كلمة رئيسية  .t .e وقت النطق  .W [(كلمة، بداية، نهاية)]
الأصوات: c.snd('اسم', الوقت, المستوى)"""
import json,datetime
from draw import *
import typo as Y
Q=json.load(open(ART+'quads.json'));PAL=dict(poster=(236,84,28),neon=(118,226,16),neon2=(236,28,34),neon3=(255,112,34),accent=(10,132,255),star=(0,240,104),wall=(8,92,42),pop=(255,190,14))
MIN=dict(poster=(.9,1.6),player=(1.0,1.8),neon=(1.0,1.6),post=(1.3,2.2),phone=(1.0,2.2),night=(1.4,2.0),notes=(1.1,1.4),steps=(1.2,2.4),stars=(1.0,1.8),wall=(.8,1.1),studio=(1.0,1.8),forward=(.8,1.2),fire=(1.6,2.4),clapper=(2.0,3.2))
MAXG=dict(poster=2,player=2,neon=3,post=3,phone=3,night=2,notes=2,steps=4,stars=2,wall=2,studio=2,forward=2,fire=3,clapper=4)
def E_rgb(v):
    """'#FF5500' أو [255,85,0]"""
    if isinstance(v,str): v=v.lstrip('#');v=[int(v[i:i+2],16) for i in(0,2,4)]
    return tuple(int(q) for q in v)
class Line:
    def __init__(s,text,key,W): s.text,s.key,s.W=text,key,W;s.t,s.e=W[0][1],W[-1][2];s.plain=text.replace(Y.T,'');s.madd=Y.T in text
    def seq(s): return [(p,a,b) for p,(w,a,b) in zip(s.plain.split(),s.W)] if len(s.plain.split())==len(s.W) else [(s.plain,s.t,s.e)]
class Ctx:
    def __init__(s,a,e,g,o,film,i): s.s,s.e,s.g,s.o,s.film,s.i=a,e,g,o,film,i;s.L=[l for q in g for l in q];s.ev=[]
    def snd(s,name,t,db=-14,**k): s.ev.append(dict(t=round(float(t),3),k=name,db=db,**k))
    def prev(s,t): return s.film.still(s.i-1) if s.i else None
    # أصوات متكررة
    def big(s,t,db=-10.5): s.snd('impact',t,db);s.snd('big',t,db-2.5)
    def go(s,t,db=-13,rate=1.): s.snd('whoosh',t,db,rate=rate)
    def typ(s,seq,db=-19.5):
        n=sum(len(w) for w,_,_ in seq);a,b=seq[0][1],seq[-1][2]
        for k in range(max(2,int(n*.8))): s.snd('key',a+(b-a-.08)*k/max(1,int(n*.8)-1),db+(k*7%5-2)*.6,rate=1+.05*((k*5)%4-1.5),pan=.2*((k%3)-1))
    def word(s,l,k=0): s.snd('big' if l.key or l.madd else 'tick',l.t,-13.5 if l.key or l.madd else -19)
P2=lambda im,k:cv2.convertScaleAbs(im,alpha=k)
def tint(name,c):
    g=art(name).astype(np.float32)/235;return (g*np.array(bgr(c),np.float32)).clip(0,255).astype(np.uint8)
@functools.lru_cache(40)
def small_shadow(n,s,o=.62): i=art(n);return shadow_of(cv2.resize(i,None,fx=s,fy=s,interpolation=cv2.INTER_AREA),14,60,o)
@functools.lru_cache(8)
def gob(n,c): g=art(n);g=g if g.ndim==2 else g[...,0];g=g.astype(np.float32)/255;return premul(np.dstack([np.full(g.shape+(3,),bgr(c),np.float32),g*255]).astype(np.uint8))
def stack(L,w,zk,zn,gap=1.12,wk='k',wn='K',hm=9999):
    """يرتب الأسطر فوق بعض: [(سطر، حجم، خط، y)] والمجموع في الوسط حول الصفر"""
    R=[(l,fit(l.text,zk if l.key else zn,wk if l.key else wn,w*(.86 if l.madd else 1)),wk if l.key else wn) for l in L];kz=next((z for l,z,_ in R if l.key),1e9);R=[(l,z if l.key else min(z,kz*1.22),f) for l,z,f in R];h=[z*gap for _,z,_ in R];q=min(1,hm/sum(h));R=[(l,z*q,f) for l,z,f in R];h=[v*q for v in h];y=-sum(h)/2;o=[]
    for (l,z,f),q in zip(R,h): o.append((l,z,f,y+q/2));y+=q
    return o
# ================================================================ 1) ملصق
def poster(c):
    s,e=c.s,c.e;L=c.L[:4];hit=L[len(L)//2 if len(L)>1 else 0].t if len(L)>1 else s+min(.5,(e-s)*.45);hit=max(hit,s+.36);d=e-hit
    x=mv(-60,(s-.05,s+.42,-10,OUT),(hit-.02,hit+.5,-60,OUT),(hit+.5,e,-46,LIN),(e-.18,e+.03,120,IN));y=mv(-40,(s,s+.45,-30,OUT),(hit-.02,hit+.8,10,OUT),(hit+.8,e,24,LIN))
    z=mv(.60,(s-.12,s+.42,1.02,OUT),(hit-.06,hit+.40,1.30,OUT),(hit+.34,e,1.30+.05*min(2.5,max(.6,d)),LIN),(e-.18,e+.03,2.5,IN))
    cam=camf(x,y,z,mv(6,(s,s+.5,-2,OUT),(hit-.04,hit+.43,-13,OUT),(hit+.43,e,-17,LIN)),mv(-4,(s,s+.5,1,OUT),(hit-.04,hit+.48,8,OUT)),mv(-2,(s,s+.5,0,OUT),(hit-.06,hit+.43,6,OUT),(hit+.38,e,9,LIN),(e-.18,e+.03,-16,IN)),1.5)
    base=tint('poster_base',c.o.get('color') or PAL['poster']);im=Sheet.of(opaque(base));k=art('poster_frame');im.a=cv2.add(cv2.multiply(im.a,cv2.merge([255-k[...,3]]*4),scale=1/255),k);note=c.o.get('note')
    if note:
        note=[note] if isinstance(note,str) else note
        for i,l in enumerate(note[:3]): im.text(l,620,1330+i*74,46,'s',(255,238,214),'c',maxw=980)
    im=im.img();R=stack(L,536,250,206,1.12,hm=520 if note else 660);y0=-66 if note else -10;pc=c.o.get('color') or PAL['poster'];tc=(255,240,220) if .3*pc[0]+.59*pc[1]+.11*pc[2]<112 else (30,14,10);Y.STYLES['pink']=(tc,None)
    for i,(l,_,_,_) in enumerate(R): c.snd('stamp',l.t,-11);c.snd('impact',l.t,-13+min(2,i)*1.5,mx=.6)
    c.snd('paper',s+.03,-14);c.go(hit+.05,-12,.9);c.snd('slide',hit+.12,-14.5)
    def draw(t):
        D=blank();plane(D,t,art('wall'),(0,0,420),1.75,cam=cam);plane(D,t,art('news'),(250,70,90),.62,(0,0,2),cam,blur=2);plane(D,t,art('red'),(170,560,70),.52,(0,0,-3),cam,blur=2);plane(D,t,art('torn'),(-400,60,60),.56,(10,0,-4),cam,blur=1.5)
        plane(D,t,small_shadow('poster_frame',.5),(14,34,8),1,cam=cam);plane(D,t,_psh(),(14,34,8),1,cam=cam);plane(D,t,im,(0,0,0),.5,cam=cam)
        for i,(l,z,f,y) in enumerate(R):
            a=min(l.t,s+.10) if i==0 else l.t;u=t-a+.12
            if u>0:
                if l.madd: md(D,t,l.text,z,'pink',a,99,min(520,wid(l.text,z,f)*1.25),(0,y0+y,-4-i),f,cam,slam(a,.3),K=1.5)
                else: tx(D,t,l.text,z,(0,y0+y,-4-i),f,tc,cam=cam,S=slam(a,.38,.26),o=clamp(u/.10),K=1.5,blur=5*(1-clamp(u/.16)))
        plane(D,t,small_shadow('card',.40),(-318,-395,-40),1,(0,0,-2),cam);plane(D,t,art('card'),(-330,-420,-60),.40,(0,0,-2),cam,blur=1);plane(D,t,small_shadow('ticket',.44),(402,-396,-20),1,(0,0,4),cam);plane(D,t,art('ticket'),(395,-416,-35),.44,(0,0,4),cam,blur=1)
        G=np.zeros_like(D);plane(G,t,gob('gobo1',(205,228,255)),lambda q:(-260+(q-s)*(450/max(1.3,e-s)),0,-20),2.7,cam=cam,mb=False);D=cv2.multiply(D,cv2.add(G,np.full_like(G,0)+np.array([98,90,78],np.uint8)),scale=1/212)
        f=mv(1700,(hit-.08,hit+.34,300,OUT),(hit+.34,e,250,LIN));o=clamp((t-hit+.08)/.06);plane(D,t,art('tape'),lambda q:(-95-(f(q)-300)*.75,470-(f(q)-300)*1.2,-440),.66,(0,0,58),cam,blur=8,o=o);plane(D,t,art('tape'),lambda q:(500+mv(500,(hit-.08,hit+.4,0,OUT))(q),150,-60),.40,(0,0,-76),cam,blur=4,o=o)
        return edge(vig(bloom(D,150,20,.35),.55),8,540,960,820,1000)
    return draw
Y.STYLES['pink']=((30,14,10),None)
@functools.lru_cache(1)
def _psh(): z=np.zeros((840,620,4),np.uint8);z[...,3]=255;return shadow_of(z,14,60,.62)
# ================================================================ 2) مشغّل الصوت
def player(c):
    s,e=c.s,c.e;T0=c.g[0];title=' '.join(l.text for l in T0);tl=Line(title,True,[w for l in T0 for w in l.W]);tr=[l for g in c.g[1:] for l in g][:4];n0=len(tr);fill=[q for q in c.o.get('tracks',['فكرة','بداية','خطوة','إصرار','رؤية','حلم','وصول','عادة']) if q not in [l.plain for l in tr]];names=[l.plain for l in tr]+fill[:9-n0]
    w,h=1700,2700;yy=np.linspace(0,1,h)[:,None,None];i=np.clip(np.array([40,34,27])*(1-yy*1.5)+np.array([16,14,8])*yy,0,255)+(fbm(h,w,3,(4,),(1,))[...,None]*.8).clip(0,2);b=Sheet.of(np.repeat(i,1,1).clip(0,255).astype(np.uint8) if i.shape[1]==w else np.broadcast_to(i,(h,w,3)).astype(np.uint8).copy())
    b.rr(1070,150,500,500,10,(222,222,220));al=c.o.get('cover','أنت').split();[b.text(q,1320,400+150*(k-(len(al[:2])-1)/2),140,'k',(150,150,150),'c',maxw=430) for k,q in enumerate(al[:2])]
    b.text(c.o.get('kind','ألبوم'),1010,300,38,'s',(220,226,230));b.circ(990,650,20,(236,190,160)).circ(990,644,8,(90,60,50));ar=c.o.get('artist','أنت');b.text(ar,952,650,36,'s',(255,255,255));b.text(f'• {datetime.date.today().year} • {len(names)} مقاطع',952-Y.width(ar,36,'s')-26,650,34,'r',(176,184,190))
    b.circ(1490,810,62,(44,214,96));ic(b,'play',1494,810,34,(10,16,12));b.rr(1330,760,72,100,12,(28,120,140)).rr(1342,772,48,76,8,PAL['poster']);[ic(b,n,x,810,30,(168,178,184),5) for n,x in(('shuffle',1240),('plus',1130),('down',1020),('dots',910))]
    b.text('#',1520,950,36,'s',(150,160,166),'c');b.text('العنوان',1430,950,36,'s',(150,160,166));b.rr(130,1000,1440,2,0,(70,80,86));sub=c.o.get('sub','براند أصلي')
    for k,n in enumerate(names):
        y=1090+k*158;o=max(.10,1-.13*max(0,k-max(1,n0)+1));b.text(sub,1430,y+68,34,'r',(150,160,166),o=o);k and b.text(str(k+1),1520,y+18,42,'r',(170,178,184),'c',o);k>=n0 and b.text(n,1430,y,56,'s',(222,228,232),o=o,maxw=1000);b.text(f'0:{(41,12,27,33,58,19,46,24,37)[k]}',200,y+18,36,'r',(150,160,166),'c',o)
    im=tex(b.img(),2,5)[...,:3];OX,OY=850,900;p=lambda x,y,z=0:(x-OX,y-OY,z);X=[(s+.34,.40,-20)];YY=[(s+.34,.40,-440)];ZZ=[(s+.34,.40,1.22)];YW=[(s+.34,.4,10)];RL=[(s+.34,.4,18)];end0=tr[0].t if tr else e;X.append((end0-.1,max(.1,end0-s-.6),-70));ZZ.append((end0-.1,max(.1,end0-s-.6),1.28))
    for k,l in enumerate(tr):
        y=1090+k*158;wd=min(900,Y.width(l.plain,76,'K'));a=l.t-.02;nx=tr[k+1].t if k+1<n0 else e;zz=min(1.75,1/max(.57,(wd+260)/1000)) if not l.key else min(1.8,960/(wd+90));yw=(-9,7)[k%2];dx=F3/zz*math.tan(math.radians(yw))*.85;X+=[(a+.12,.36,1430-wd/2-OX+44+dx),(nx-.1,max(.08,nx-a-.35),1430-wd/2-OX+20+dx)];YY+=[(a+.12,.36,y-OY+10),(nx-.1,max(.08,nx-a-.35),y-OY+34)];ZZ+=[(a+.12,.36,zz),(nx-.1,max(.08,nx-a-.35),zz*1.07)];YW.append((a+.12,.36,yw));RL.append((a+.12,.36,(-11,6)[k%2]))
    X.append((e+.03,.20,200));ZZ.append((e+.03,.20,ZZ[-1][2]*1.12));YY.append((e+.03,.20,YY[-1][2]+230));cam=camf(path(420,X),path(-300,YY),path(.92,ZZ),path(22,YW),mv(-10,(s-.06,s+.34,-4,OUT)),path(30,RL),2.)
    c.go(s,-12.5);c.big(tl.t+.02,-10);c.snd('shimmer',tl.t+.06,-22)
    for l in tr: c.go(l.t-.04,-14,1.1);(c.snd('click',l.t-.08,-16),c.word(l)) if l.key else [c.snd('tick',a,-19) for _,a,_ in l.seq()]
    zt=fit(title,212,'k',640*(.86 if tl.madd else 1))
    def draw(t):
        D=blank((3,8,10));plane(D,t,im,p(850,1350),1,cam=cam);md(D,t,title,zt,'big',tl.t,99,640,p(690,452,-14),cam=cam,K=1.35)
        for k,l in enumerate(tr):
            y=1090+k*158
            if t<l.t-.12: continue
            if l.key: tx(D,t,l.plain,fit(l.plain,80,'K',820),p(1430,y-4,-8),'K',(255,)*3,'r',cam,slam(l.t),o=clamp((t-l.t+.1)/.08),glow=((255,)*3,.55),K=1.8)
            else: tx(D,t,typed(l.seq(),t,.10),fit(l.plain,74,'K',900),p(1430,y-4,-6),'K',(255,)*3,'r',cam,glow=((190,255,210),.35),K=1.7)
            if k==0:
                for j in range(4): hh=14+26*abs(math.sin(t*9+j*1.7));q=np.zeros((60,10,4),np.uint8);q[int(60-hh):]=(96,214,44,255);plane(D,t,q,p(1499+j*14,1098,-4),1,cam=cam,mb=False)
        return edge(vig(bloom(D,170,26,.5),.45),13,560,960,640,760,1.3,.35)
    return draw
# ================================================================ 3) أزرار النيون
flick=lambda t,a:0 if t<a else(.35 if t-a<.035 else .1 if t-a<.07 else .9 if t-a<.10 else .5 if t-a<.13 else 1.)
@functools.lru_cache(8)
def _arr(c): s=Sheet(330,330).circ(165,165,150,c);ic(s,'arrow',165,165,100,(255,244,236),30);return s.img()
lit=lambda c,k=.55:tuple(int(v+(255-v)*k*(v>90)) for v in c)
def neon(c):
    s,e=c.s,c.e;L=c.L[:3];C=[PAL['neon'],PAL['neon2'],PAL['neon3']];I=[];a_=lambda l:l.t-.08;first=len(L)>1 and wid(L[0].plain,104,'K')<=248
    if first: I.append(('ball',L[0],220,-300,300,C[0]));rest=[(L[1],-240,-300,540,C[0])]+([(L[2],-90,0,620,C[1])] if len(L)>2 else [])
    else: rest=[(l,-90+(k%2)*10,-300+300*k,(640,620,640)[k],C[k]) for k,l in enumerate(L)]
    I+=[('pill',*r) for r in rest];last=I[-1];rows={i[3] for i in I};K=[];ends=[i[1].t for i in I[1:]]+[e]
    for k,(kd,l,x,y,w,cc) in enumerate(I): zz=(1.9 if kd=='ball' else min(1.32,960/(w+80)));fin=k==len(I)-1;K.append((l.t+.10,.36,x*.9 if not fin else (x*.35 if first else 80),y+45 if not fin else -40+(y*.2),zz if not fin else 1.06 if first else .97))
    X=path(330,[(a,d,x) for a,d,x,y,z in K]+[(e+.04,.22,0)]);YY=path(-60,[(a,d,y) for a,d,x,y,z in K]+[(e+.04,.22,0)]);ZZ=path(2.5,[(max(a,s+.3),d,z) for a,d,x,y,z in K]+[(e-.2,max(.1,e-K[-1][0]-.3),1.10 if first else 1.01),(e+.02,.24,.92)])
    r=lambda q:path(q,[(s+.35,.35,-q/3),(K[-1][0],.3,q*.4),(e+.04,.22,0)]);cam=camf(X,YY,ZZ,r(-14),r(8),r(5),1.5);END=lambda t:cam(t) if t<e else (0,0,F3-F3/.92,0,0,0)
    c.snd('air',s+.02,-12)
    for k,i in enumerate(I): c.snd('buzz',a_(i[1]),-14.5,pan=(.3,-.3,0)[k%3]);c.snd('impact',i[1].t,-13+k*.8,mx=.6);k and c.go(i[1].t,-14,1.15)
    def lamps(t):
        N=np.zeros((H,W,3),np.uint8);P=lambda im,x,y,o=1,S=1,r=0:plane(N,t,im,(x,y,0),S,(lambda q:(0,0,r(q))) if callable(r) else (0,0,r),END,o);sw=last[1].t
        for kd,l,x,y,w,cc in I:
            f=flick(t,a_(l));dk=tuple(int(v*.45) for v in cc)
            if kd=='ball': f and P(pill(300,300,lit(cc),7,tuple(int(v*.88) for v in cc)),x,y,f);P(pill(92,250,(12,74,50)),x+220,y,.95);tx(N,t,'!!',84,(x+220,y,-4),'K',lit(C[0],.2),cam=END);continue
            P(pill(w,216,dk if f<.5 else tuple(int(v*.8) for v in cc),7),x,y,.45+.55*f)
            if f: tx(N,t,l.plain,fit(l.plain,144,'k',w-96),(x,y,-6),'k',lit(cc,.25),cam=END,o=f,glow=(cc,.95),S=slam(l.t+.02,.22,.25))
            if not(first and y==-300): P(_arr(cc),x+w/2+190,y,1,1,mv(135,(l.t-.55,l.t-.1,205,BACK),(l.t-.05,l.t+.3,180,BACK)))
        if 0 not in rows: P(_arr(C[1]),420,0,1,1,180);P(pill(620,216,tuple(int(v*.4) for v in C[1]),7),-90,0,.6)
        if 0 in rows and first or len(I)<3 and 0 in rows: P(pill(104,236,(255,60,50),6,(255,250,246)),-480,0)
        if 300 not in rows:
            P(pill(560,216,C[2],7),250,300,.4+.6*clamp((t-sw+.3)/.2));[P(pill(96,96,q),430-k*120,300,flick(t,sw-.04+k*.07) if t>sw-.04+k*.07 else .12) for k,q in enumerate((C[0],C[1],(255,122,30),(40,160,255)))];P(_arr(C[2]),-195,300,1,1,mv(-60,(sw-.5,sw-.1,20,BACK),(sw+.15,sw+.5,-135,BACK)));P(pill(110,236,C[2]),-425,300)
        return N
    def full(t):
        N=lamps(t);D=cv2.add(blank((2,12,14)),N);lu=cv2.merge([cv2.max(cv2.max(N[...,0],N[...,1]),N[...,2])]*3);q=cv2.resize(N,(W//4,H//4),interpolation=cv2.INTER_AREA);b=cv2.addWeighted(cv2.GaussianBlur(q,(0,0),3.2),.70,cv2.GaussianBlur(q,(0,0),14),.80,0);D=cv2.add(D,cv2.multiply(cv2.resize(b,(W,H)),255-cv2.convertScaleAbs(lu,alpha=.88),scale=1/255))
        if first: l,x,y=I[0][1:4];tx(D,t,l.plain,fit(l.plain,104,'K',250),(x,y,-4),'K',tuple(int(v*.2) for v in C[0]),cam=END,o=flick(t,a_(l)))
        return D
    def draw(t):
        D=edge(vig(full(t),.35,2.6,540,960,820,820),9,540,960,760,760)
        if c.o.get('bars',True): D[:430]=0;D[1490:]=0
        return D
    draw.live=full;return draw
# ================================================================ 4) منشور
def post(c):
    s,e=c.s,c.e;L=c.L;stamp=L[-1] if L[-1].key and len(L)>1 else None;R=(L[:-1] if stamp else L)[:2];nm=c.o.get('names',['حسابك','متابع']);nm=(nm+nm)[:2];BK=(20,20,22);X=1130;V=(40,140,250);w,h=1300,2300;b=Sheet(w,h);b.circ(X-52,250,56,(12,12,14)).text(nm[0][:3],X-52,248,38,'K',(250,)*3,'c');b.text(nm[0],X-130,222,54,'K',BK,maxw=600);n0=min(600,Y.width(nm[0],54,'K'))
    ic(b,'badge',X-130-n0-40,226,23,V);ic(b,'note',X-150,290,17,BK,5);b.text(c.o.get('sound','صوت أصلي'),X-182,290,36,'r',(60,60,66));ic(b,'dots',200,250,30,BK,9);x=X-30
    for n,v in zip(('heart','comment','repost','send'),c.o.get('counts',['12,480','96','318','540'])): ic(b,n,x,1470,27,BK,6);b.text(v,x-48,1470,40,'s',BK);x-=48+Y.width(v,40,'s')+66
    W0=[]
    for k in range(max(1,len(R))): b.text(nm[k],X,1572+102*k,52,'K',BK,maxw=360);n=min(360,Y.width(nm[k],52,'K'));k or ic(b,'badge',X-n-36,1576,22,V);W0.append(X-n-(86 if k==0 else 34))
    d=datetime.date.today();dy=102*(len(R)-2) if R else -102;b.text('عرض كل التعليقات',X,1774+dy,42,'r',(120,120,126));b.text(c.o.get('date') or date_ar(d),X,1842+dy,34,'r',(130,130,136));im=b.img();p=lambda x,y,z=0:(x-650,y-868,z);media=c.o.get('image');mfix=None
    if media:
        q=imread(c.film.path(media))
        if q is None: raise SystemExit(f'الصورة غير موجودة: {media}')
        q=q[...,:3];k=max(1080/q.shape[1],1060/q.shape[0]);q=cv2.resize(q,None,fx=k,fy=k,interpolation=cv2.INTER_AREA if k<1 else cv2.INTER_CUBIC);a_,b_=(q.shape[0]-1060)//2,(q.shape[1]-1080)//2;mfix=q[a_:a_+1060,b_:b_+1080].copy()
    elif not c.i: import fire;mfix=cv2.resize(fire.fire(20),(1263,1060))[:,90:1170].copy()
    XX=[(s+.30,.34,0)];YY=[(s+.30,.34,40)];ZZ=[(s+.26,.30,.80)];zr=[]
    for k,l in enumerate(R):
        zf=fit(l.plain,56,'s',W0[k]-60);wd=Y.width(l.plain,zf,'s');zr.append(zf);a=l.t+.18 if k else max(l.t+.18,s+.55);zz=min(1.55,960/(wd+70));r0=W0[k]-650;nx=(R+[stamp] if stamp else R+[None])[k+1];b_=(nx.t if nx else e)-.05;XX+=[(a,.38,r0-min(wd,620)/2+20),(b_,max(.1,b_-a-.05),r0-wd/2-6)];yv=1572+102*k-868;YY+=[(a,.40,yv-140),(b_,max(.1,b_-a-.05),yv-120)];ZZ+=[(a,.40,zz),(b_,max(.1,b_-a-.05),zz*1.06)]
        c.typ(l.seq());c.go(a-.2,-14,1.1)
    if stamp: a=stamp.t;XX+=[(a+.06,.22,-90),(e-.1,max(.1,e-a-.3),-112)];YY+=[(a+.06,.22,1130),(e-.1,max(.1,e-a-.3),1150)];ZZ+=[(a+.04,.20,1.28),(e-.1,max(.1,e-a-.3),1.35)];c.go(a-.05,-13,1.2);c.big(a,-9);c.snd('marker',a+.16,-13.5)
    XX.append((e+.06,.24,900));cam=camf(path(0,XX),path(0,YY),path(1.0,ZZ),mv(0,(s,s+.6,6,IO),(R[-1].t,R[-1].t+.45,-6,IO)),mv(0,(s,s+.6,5,IO)),mv(0,(s,s+.3,-1.5,IO),(s+.25,s+.65,3,IO),(R[-1].t,R[-1].t+.4,-3,IO)),2.);c.go(s+.08,-12.5);c.snd('pop',s+.02,-15)
    def draw(t):
        D=blank((250,250,250));m=mfix if mfix is not None else c.film.media(c.i-1,t)[430:1490];plane(D,t,np.ascontiguousarray(m),p(650,868),1,cam=cam);plane(D,t,im,p(650,1150),1,cam=cam,o=fade(t,s,.16))
        for k,l in enumerate(R): tx(D,t,typed(l.seq(),t,.08),zr[k],p(W0[k],1570+102*k,-3),'s',BK,'r',cam,K=1.6)
        if stamp and t>stamp.t-.12:
            a=stamp.t;md(D,t,stamp.text,250,'ink',a,99,600,p(600,2060,-70),cam=cam,S=slam(a,.5,.22),rot=(0,0,-4),K=1.2);u=clamp((t-a-.16)/.24);u>0 and plane(D,t,stroke('under',600,int(u*14),(236,30,34),13),p(600,2210,-70),1,(0,0,-4),cam)
        return edge(vig(D,.20,3.),9,560,960,700,860,1.3,.42)
    return draw
MN=['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر'];DY=['الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت','الأحد']
date_ar=lambda d,day=False:(DY[d.weekday()]+' ' if day else '')+f'{d.day} {MN[d.month-1]}'+('' if day else f' {d.year}')
# ================================================================ 5) جوال على خشب
PS=.62;PW,PH=1120,2060
def _onscreen(x,y): v=cv2.getPerspectiveTransform(np.float32([[0,0],[1000,0],[1000,2110],[0,2110]]),np.float32(Q['phone']))@np.array([x,y,1.]);return (v[0]/v[2]-PW/2)*PS,(v[1]/v[2]-PH/2)*PS
def _phone(clock,date):
    s=Sheet(1000,2110);IVV=(236,232,226);s.rr(0,0,1000,2110,0,(13,12,12)).rr(360,54,280,78,39,(0,0,0));s.text('أنت',890,92,38,'s',IVV);ic(s,'sig',150,92,24,IVV);ic(s,'wifi',210,96,24,IVV,6);ic(s,'bat',282,92,26,IVV,5);s.text(date,500,230,50,'s',IVV,'c');i=s.a
    q=Sheet(1000,400).text(clock,500,200,330,'K',(255,250,244),'c',maxw=900).img();q=cv2.copyMakeBorder(cv2.resize(q,(900,1240),interpolation=cv2.INTER_CUBIC)[180:1060],0,0,50,50,cv2.BORDER_CONSTANT);a=q[...,3].astype(np.float32)/255;e=np.clip(a-cv2.erode(a,np.ones((9,9))),0,1);yy=np.linspace(0,1,a.shape[0])[:,None];G=a*(.23+.12*yy)+e*.34;o=i[280:280+a.shape[0],:,:3].astype(np.float32);i[280:280+a.shape[0],:,:3]=(o+G[...,None]*(np.array([214,228,236])-o)).clip(0,255).astype(np.uint8)
    [s.circ(x,1930,62,(46,44,42),.95) for x in(150,850)];ic(s,'torch',150,1930,30,IVV,6);ic(s,'camera',850,1930,32,IVV);s.rr(330,2064,340,12,6,IVV);m=Sheet(1000,2110).rr(0,0,1000,2110,150,(255,)*3).a[...,3];sc=cv2.merge([cv2.multiply(q_,m,scale=1/255) for q_ in cv2.split(s.a)]);g=cv2.warpPerspective(sc,cv2.getPerspectiveTransform(np.float32([[0,0],[1000,0],[1000,2110],[0,2110]]),np.float32(Q['phone'])),(PW,PH),flags=cv2.INTER_AREA)
    ph=art('phone');o=ph.copy();o[...,:3]=cv2.add(cv2.multiply(ph[...,:3],cv2.merge([255-g[...,3]]*3),scale=1/255),g[...,:3]);r=np.zeros((PH,PW),np.uint8);cv2.fillPoly(r,[np.int32([(250,0),(520,0),(980,PH),(700,PH)])],255);r=cv2.GaussianBlur(r,(0,0),30).astype(np.float32)/255*.055*(g[...,3]/255.);o[...,:3]=np.minimum(255,o[...,:3]+r[...,None]*np.array([190,220,255]));return o
@functools.lru_cache(1)
def _phsh():
    a=cv2.resize(art('phone')[...,3],None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA);p=140;m=cv2.copyMakeBorder(a,p,p,p,p,cv2.BORDER_CONSTANT);b=np.maximum(cv2.GaussianBlur(np.roll(m,(26,34),(0,1)),(0,0),20).astype(np.float32)*.72,cv2.GaussianBlur(np.roll(m,(8,9),(0,1)),(0,0),6).astype(np.float32)*.60);z=np.zeros(m.shape+(4,),np.uint8);z[...,3]=b.astype(np.uint8);return z
@functools.lru_cache(4)
def _bub(w,h): r=np.random.default_rng(12);s=Sheet(w+80,h+130);cx,cy=w/2+40,h/2+20;P=[(cx+w/2*(1+.07*r.normal())*math.cos(a),cy+h/2*(1+.07*r.normal())*math.sin(a)) for a in np.linspace(0,2*math.pi,15)[:-1]];i=min(range(len(P)),key=lambda k:abs(P[k][0]-w*.4)+abs(P[k][1]-h));P.insert(i+1,(w*.30,h+118));return s.poly(P,(255,248,226)).img()
@functools.lru_cache(80)
def _blue(w): s=Sheet(w+90,190);s.rr(20,20,w,140,66,(24,140,244));return s.poly([(w-20,120),(w+18,150),(w+62,170),(w+10,168),(w-50,158)],(24,140,244)).img()
HX=[(.12,.70,70,.9),(.20,.80,44,.6),(.30,.62,30,.5),(.78,.16,60,.8),(.84,.30,34,.5),(.66,.88,86,.7),(.90,.72,50,.6),(.08,.24,52,.6),(.50,.94,30,.5)]
@functools.lru_cache(12)
def _hexa(r): m=int(r*1.4)+6;s=Sheet(2*m,2*m);P=[(m+r*math.cos(a),m+r*math.sin(a)) for a in np.linspace(.3,.3+2*math.pi,7)[:-1]];s.poly(P,(255,214,170),.55).line(P+[P[0]],3,(255,230,200),.8);return cv2.GaussianBlur(s.img(),(0,0),1.6+r*.03)
def flares(D,t,cx,cy,k=.30):
    G=np.zeros_like(D)
    for i,(x,y,r,o) in enumerate(HX): plane(G,t,_hexa(r),((x-.5)*W+cx*(.4+.1*i)+14*math.sin(t*.9+i),(y-.5)*H+cy*(.4+.1*i)+18*math.sin(t*.7+i*2),0),1,o=o*k,mb=False,bl='a')
    return scr(D,G)
@functools.lru_cache(4)
def _box_sh(w,h): z=np.zeros((h+160,w+160,4),np.uint8);cv2.rectangle(z,(80,80),(w+80,h+80),(0,0,0,150),-1);z[...,3]=cv2.GaussianBlur(z[...,3],(0,0),24);return z
def phone(c):
    s,e=c.s,c.e;G=c.g[:3];n=len(G);nw=sum(len(l.W) for l in G[0]);kinds=c.o.get('as') or (['bubble','notice','reply'] if n==3 else ['bubble' if nw<=2 else 'notice','reply'] if n==2 else ['bubble' if nw<=3 else 'reply']);g=dict(zip(kinds,G));ph=_phone(c.o.get('time','10:08'),date_ar(datetime.date.today(),True));nm=c.o.get('name','رسالة جديدة')
    XX,YY,ZZ,RL=[(s+.36,.42,20)],[(s+.34,.40,20)],[(s+.34,.40,.98)],[(s+.4,.45,-5)];ends=[q[0].t for q in G[1:]]+[e];B=N=Rp=None;c.go(s,-11.5,.95);c.snd('knock',s+.06,-14)
    for k,(kd,q) in enumerate(g.items()):
        a,b=q[0].t,ends[k]-.12
        if kd=='bubble':
            L=q[:3];z=min(118,min(fit(l.plain,118,'k',430) for l in L));bw=int(min(560,max(Y.width(l.plain,z,'k') for l in L)*1.42+60));bh=int(300+z*1.15*(len(L)-1)+100);bx,by=_onscreen(470,1560);B=dict(L=L,z=z,im=_bub(bw,bh),x=bx,y=by-40*(len(L)-1),h=bh,a=a);YY+=[(a+.16,.24,60)];ZZ+=[(b,max(.1,b-a-.1),1.06)];c.snd('pop',a-.08,-11.5,rate=.8);[c.word(l) for l in L if l.key]
        if kd=='notice':
            seq=[w for l in q for w in l.seq()];txt=' '.join(w for w,_,_ in seq);x,y=_onscreen(500,1500);N=dict(a=a-.18,seq=seq,z=fit(txt,38,'s',560),x=x,y=y);XX+=[(a+.12,.32,26),(b,max(.1,b-a-.2),8)];YY+=[(a+.12,.32,210),(b,max(.1,b-a-.2),196)];ZZ+=[(a+.12,.32,1.28),(b,max(.1,b-a-.2),1.33)];RL+=[(a+.12,.32,2.5)];c.snd('notify',a-.14,-11);c.typ(seq,-20.5);c.go(a,-14.5,1.2)
            i=Sheet(1180,250).rr(0,0,1180,250,62,(250,249,247)).circ(1080,125,72,(44,44,46));i.text(nm[:3],1080,122,46,'K',(240,)*3,'c').rr(1002,160,56,56,18,(52,200,90));ic(i,'comment',1030,186,17,(255,)*3,5);i.circ(1146,40,30,(232,40,40)).text('1',1146,38,34,'K',(255,)*3,'c');i.text(nm,970,78,50,'K',(26,26,28),maxw=640).text('الآن',60,74,38,'r',(120,120,126),'l');N['im']=i.img()
            mk=next((l for l in q if l.key),None)
            if mk: N['mk']=mk;m=mk.t;XX+=[(m+.26,.32,-120)];YY+=[(m+.26,.32,60)];ZZ+=[(m+.26,.32,.90)];c.snd('marker',m,-15);c.snd('marker',m+.26,-16,rate=1.25)
        if kd=='reply':
            seq=[w for l in q for w in l.seq()];txt=' '.join(w for w,_,_ in seq);z=fit(txt,60,'s',840);wd=[Y.width(' '.join(w for w,_,_ in seq[:i+1]),z,'s') for i in range(len(seq))];ky=next((l for l in q if l.key),None);bx,by=60,150;R0=dict(seq=seq,z=z,wd=wd,ky=ky,bx=bx,by=by,a=a);Rp=R0;mid=seq[len(seq)//2][1];full=wd[-1]+100;XX+=[(a+.20,.34,bx-min(full,520)/2),(max(a+.3,mid),max(.1,mid-a-.2),bx-min(full,760)/2-20)];ZZ+=[(a+.20,.34,1.14),(max(a+.3,mid),max(.1,mid-a-.2),min(1.12,1000/(full*.92+60)))];YY+=[(a+.20,.34,140)];RL+=[(a+.20,.34,-1)]
            if ky:
                m=ky.t;i1=next(i for i,w in enumerate(seq) if w[1]>=m-1e-6);kr=wd[i1-1] if i1 else 0;j=i1+len(ky.W)-1;kx=bx-32-(kr+wd[j])/2;R0.update(kx=kx,kw=wd[j]-kr);XX+=[(m+.10,.30,kx+110),(e-.1,max(.1,e-m-.3),kx+96)];ZZ+=[(m+.10,.30,1.50),(e-.1,max(.1,e-m-.3),1.56)];RL+=[(m+.1,.3,-4)];c.snd('big',m,-12.5);c.snd('marker',m+.10,-14);c.go(m-.05,-14,1.2)
            else: XX+=[(e-.1,max(.1,e-mid-.2),bx-full/2+20)];ZZ+=[(e-.1,max(.1,e-mid-.2),min(1.1,980/full))]
            c.snd('send',a-.08,-11.5);[c.snd('tick',b_,-20) for _,b_,_ in seq[1:]]
    XX.append((e+.06,.24,XX[-1][2]-130));cam=camf(path(-900,XX),path(-40,YY),path(1.06,ZZ),mv(10,(s-.06,s+.4,-3,OUT),(s+.4,e,4,LIN)),mv(5,(s-.06,s+.4,0,OUT)),path(-10,RL),2.6);gone=Rp['a']-.12 if Rp else 99
    def draw(t):
        D=blank((60,40,24));plane(D,t,art('wood'),(-160,60,40),1.9,cam=cam);G_=np.zeros_like(D);plane(G_,t,gob('gobo2',(255,238,214)),lambda q:(-190+14*math.sin(q*.5),40+(q-s)*7,0),2.84,(0,0,-3),cam,mb=False);plane(D,t,_phsh(),(10,6,30),PS*2,cam=cam);plane(D,t,ph,(0,0,0),PS,cam=cam)
        if B and t>B['a']-.13:
            S=lambda q:pop(q,B['a']-.13,.34,.35);x,y=B['x'],B['y'];plane(D,t,B['im'],(x,y,-4),S,lambda q:(0,0,-5+3*math.sin(q*2.2)),cam);m=len(B['L'])
            for i,l in enumerate(B['L']): tx(D,t,l.plain,B['z'],(x-4,y-45+(i-(m-1)/2)*B['z']*1.2,-6),'k',(22,18,16),cam=cam,S=S,rot=(0,0,-6),o=1 if i==0 else clamp((t-l.t+.1)/.1),K=1.5)
        D=cv2.multiply(D,cv2.add(G_,np.full_like(G_,0)+np.array([60,70,86],np.uint8)),scale=1/238)
        if N and t>N['a']:
            f=lambda q:(N['x'],N['y']-240*(1-OUT((q-N['a'])/.30)),-46);o=clamp((t-N['a'])/.10);plane(D,t,_box_sh(1180,250),lambda q:(f(q)[0]+8,f(q)[1]+20,-30),.60,cam=cam,o=o*.8);plane(D,t,N['im'],f,.60,cam=cam,o=o);tx(D,t,typed(N['seq'],t),N['z']*.86,(N['x']+228,N['y']+28,-47),'s',(40,40,44),'r',cam,K=2.4)
            mk=N.get('mk')
            if mk and t>mk.t-.1: o=.96*(1-fade(t,gone,.2));md(D,t,mk.text,104,'chalk',mk.t,99,330,(-455,330,10),cam=cam,rot=(0,0,-8),o=o);u=clamp((t-mk.t-.05)/.32);u>0 and plane(D,t,_arrow(int(u*20)),(-430,190,10),1,cam=cam,o=o)
        if Rp and t>Rp['a']-.14:
            q_=Rp;seq,wd,z,bx,by=q_['seq'],q_['wd'],q_['z'],q_['bx'],q_['by'];wf=mv(wd[0]+100,*[(w[1]-.14,w[1]+.08,wd[i]+100,OUT) for i,w in enumerate(seq) if i]);im=_blue(int(round(wf(t)/4)*4));iw=im.shape[1];S=lambda q:pop(q,q_['a']-.14,.28,.5);plane(D,t,_box_sh(max(8,iw-130),100),(bx-6-(iw-130)/2,by+18,-50),1,(0,0,-2),cam,o=.8*clamp((t-q_['a'])/.1));plane(D,t,im,(bx,by,-90),S,(0,0,-2),cam,anc=(iw-90,95))
            for i,(w,a,b) in enumerate(seq):
                if t<a-.1: break
                off=wd[i]-Y.width(w,z,'s') if i else 0;tx(D,t,w,z,lambda q,a=a,off=off:(bx-32-off*.9994,by-6+off*.0349+26*(1-OUT((q-a+.1)/.2)),-92),'s',(255,)*3,'r',cam,o=clamp((t-a+.1)/.10),rot=(0,0,-2),K=1.7)
            if q_['ky']: u=clamp((t-q_['ky'].t-.08)/.26);u>0 and plane(D,t,stroke('under',int(q_['kw']),int(u*14),(255,40,48),8),(q_['kx'],by+48+abs(bx-32-q_['kx'])*.0349,-93),1,(0,0,-2),cam)
        cx,cy=cam(t)[:2];return edge(vig(flares(bloom(D,218,30,.45),t,-cx*.5,-cy*.5,.34),.42,2.2),9,540,960,740,900,1.4,.5)
    return draw
@functools.lru_cache(24)
def _arrow(k):
    s=Sheet(420,300);u=np.linspace(0,1,40)[:max(2,int(2*k))];P=[(70+250*v,250-190*v-70*math.sin(v*2.6)) for v in u];s.line(P,13,(250,244,232))
    if k>=17: x,y=P[-1];s.line([(x-70,y-26),(x,y),(x-34,y+58)],13,(250,244,232))
    return s.img()
# ================================================================ 6) الليل والساعة
K6=1080/1300;KN=1080/1040;P6=lambda x,y:((x-650)*K6,(y-1150)*K6);SPC=dict(b0=((30,36,46),(196,170,120)),b1=((92,34,30),(236,206,160)),b2=((196,182,158),(52,42,38)),b3=((150,74,58),(248,226,196)))
@functools.lru_cache(2)
def _books(T):
    im=art('night_tab').copy();g=cv2.GaussianBlur(cv2.cvtColor(im[...,:3],cv2.COLOR_BGR2GRAY),(0,0),4).astype(np.float32)
    for (n,(b,c)),t in zip(SPC.items(),T):
        q=np.float32(Q['spines'][n])*.8;s=Sheet(1800,200).text(t,900,96,96,'s',c,'c',maxw=1250);m=cv2.warpPerspective(s.a,cv2.getPerspectiveTransform(np.float32([[0,0],[1800,0],[1800,200],[0,200]]),q),(im.shape[1],im.shape[0]),flags=cv2.INTER_AREA).astype(np.float32);k=np.clip(g/(.114*b[2]+.587*b[1]+.299*b[0]),.05,2.0)[...,None];im[...,:3]=(im[...,:3]*(1-m[...,3:]/255)+m[...,:3]*k).clip(0,255).astype(np.uint8)
    return im
SG={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abcdfg'}
@functools.lru_cache(300)
def _digits(s_,col=(255,84,30)):
    s=Sheet(1000,310);x=130
    for ch in s_:
        if ch==':': [s.circ(x+16,y,14,col) for y in(110,200)];x+=66;continue
        w,h,y,q=130,200,55,11;sg=dict(a=((x+q,y),(x+w-q,y)),b=((x+w,y+q),(x+w,y+h/2-q)),c=((x+w,y+h/2+q),(x+w,y+h-q)),d=((x+q,y+h),(x+w-q,y+h)),e=((x,y+h/2+q),(x,y+h-q)),f=((x,y+q),(x,y+h/2-q)),g=((x+q,y+h/2),(x+w-q,y+h/2)))
        for k in 'abcdefg': s.line(sg[k],20,col,1. if k in SG[ch] else .06)
        x+=w+48
    return s.img()
def night(c):
    s,e=c.s,c.e;A=c.g[0][:3];B=c.g[1] if len(c.g)>1 else [];hh,mm=[int(v) for v in c.o.get('clock','02:00').split(':')];tot=hh*60+mm or 1440;tot=tot if tot>=60 else tot+60;books=_books(tuple((c.o.get('books') or ['بداية جديدة','أفكار الفجر','من الصفر','اصنع قصتك'])[:4]));last=B[-1] if B else None;zt=(B[0].t if B else max(A[-1].e+.15,e-1.0));zt=min(zt,e-.55);go=bool(B) or A[-1].t+.42<zt;zt=zt if go else e-.30;see=e-.35 if not go else zt+.36 if not last else max(zt+.36,min(last.t-.05,e-.3))
    R=stack(A,860,220,122,1.16);y0=-400;w_=lambda *k:k if go else ()
    cam=camf(path(14,[(s+.4,.44,-12),(zt-.05,max(.1,zt-s-.5),-24),*w_((zt+.35,.40,-214),(e-.05,max(.1,e-zt-.45),-234))]),path(-190,[(s+.4,.44,-150),(zt-.05,max(.1,zt-s-.5),-128),*w_((zt+.35,.40,236),(e-.05,max(.1,e-zt-.45),222))]),mv(1.32,(s-.04,s+.4,1.09,OUT),(s+.4,zt,1.13,LIN),*w_((zt-.05,zt+.35,1.78,IO),(zt+.35,e-.1,1.92,LIN)),(e-.22,e+.02,3.2 if go else 2.0,IN)),mv(-.6,(s,zt,.4,LIN),*w_((zt-.05,zt+.35,-3,IO),(zt+.35,e,-1,LIN))),0,mv(0,*w_((zt-.05,zt+.35,-2,IO))),2.0)
    ez=lambda t:min(tot,int(tot*EIO(clamp((t-s-.05)/max(.3,see-s-.05)))));c.go(s,-12,.85);c.snd('impact',s+.04,-13,rate=.9);[c.word(l) for l in A]
    for k in range(26): u=k/25;c.snd('clock',s+.1+(see-s-.15)*(.5+.5*math.copysign(abs(2*u-1)**.42,u-.5)),-24+6*math.sin(math.pi*u),rate=1+.12*(k%2))
    go and c.go(zt+.05,-12.5);[c.snd('beep',see+.05+q,-19) for q in(0,.13,.52,.65)];c.snd('impact',see+.03,-12);last and c.snd('shimmer',last.t,-18);zf=Q['clock']
    def draw(t):
        D=blank((6,5,5));Z=lambda z:(F3+z)/F3;plane(D,t,art('night_wall'),(0,0,420),KN*Z(420)*1.10,cam=cam);cx,cy=cam(t)[:2];G0=np.zeros_like(D);G1=np.zeros_like(D);sw=mv(700,(s,s+min(1.4,zt-s),170,SOFT),(zt,e,40,LIN))(t)
        for st,Ds in(('dim',G0),('cream',G1)):
            for l,z,f,y in R:
                w=min(860,wid(l.text,z,f)*(1.22 if l.madd else 1));x=420-w/2
                if l.key or l.madd: md(Ds,t,l.text,z,st,l.t,99,w,(x,y0+y,6),f,cam)
                else: rise(Ds,t,l.plain,z,x,y0+y,l.t,f,(104,66,50) if st=='dim' else (255,238,218),cam,glow=None if st=='dim' else ((255,170,100),.55),K=1.2)
        m=np.clip(((_GX_-540)*.80+(_GY_-560)*(-.35)-sw+260)/260,0,1);m=m*m*(3-2*m);D=cv2.add(D,cv2.convertScaleAbs(G0,alpha=.95));D=scr(D,cv2.multiply(G1,cv2.merge([(m*255).astype(np.uint8)]*3),scale=1/255));plane(D,t,books,(0,0,0),KN,cam=cam);f=SX(clamp((t-(last.t if last else see)+.15)/.5))
        if f>0:
            g=np.exp(-(((_GX_-60)/620)**2+((_GY_-520)/900)**2))*f;D=scr(D,(g[...,None]*np.array([120,70,34],np.float32)).clip(0,255).astype(np.uint8))
        if B:
            for i,l in enumerate(B): n=len(B)-1-i;z=132 if l.key or l.madd or len(B)==1 else 84;md(D,t,l.text,z,'glow' if l is last else 'cream',l.t,99,min(430,wid(l.text,z,'k')*1.25),(-236,-2-n*140,60),cam=cam,K=1.6)
        z=-110;plane(D,t,art('night_clk'),(0,0,z),KN*Z(z),cam=cam);v=ez(t);im=_digits(f'{v//60%24:02d}:{v%60:02d}');on=1 if t<see+.1 or (t*3.2)%1<.72 else .55;q=np.float32([P6(*p) for p in zf])*Z(z);wh=((q.max(0)-q.min(0))*2).astype(int)+2;g=cv2.warpPerspective(im,cv2.getPerspectiveTransform(np.float32([[0,0],[1000,0],[1000,310],[0,310]]),(q-q.min(0))*2),(int(wh[0]),int(wh[1])),flags=cv2.INTER_AREA);g=cv2.copyMakeBorder(g,70,70,70,70,cv2.BORDER_CONSTANT);k=1+.7*clamp((t-see)/.2);g=cv2.add(g,cv2.addWeighted(cv2.GaussianBlur(g,(0,0),9),.9*k,cv2.GaussianBlur(g,(0,0),26),1.1*k,0));ce=(q.min(0)+q.max(0))/2;G=np.zeros_like(D);plane(G,t,g,(float(ce[0]),float(ce[1]),z-1),.5,cam=cam,bl='a',o=on);D=scr(D,G)
        return edge(vig(flares(bloom(D,150,26,.4),t,-cx*.6,-cy*.3,.10),.55,2.2),8,540,960,760,900,1.4,.5)
    return draw
from engine import _GX as _GX_,_GY as _GY_
# ================================================================ 7) مذكرة
@functools.lru_cache(8)
def _cir(n,c=(30,30,34),bg=(255,255,255),r=52): p=40;s=Sheet(2*(r+p),2*(r+p)).circ(r+p,r+p,r,bg);ic(s,n,r+p,r+p,r*.42,c,6);return soft(s.img(),6,12)
def notes(c):
    s,e=c.s,c.e;two=len(c.g)>1;T0=' '.join(l.plain for l in c.g[0]) if two else c.o.get('title','فكرة');bd=[l for g in(c.g[1:] if two else c.g) for l in g][:4];XR=456;zs=[fit(l.plain,60,'r',900) for l in bd];wd=[Y.width(l.plain,z,'r') for l,z in zip(bd,zs)];wm=max(wd+[430]);tm=c.g[0][0].t if two else None
    b=Sheet(1000,90);bk=(20,20,22);b.text(c.o.get('time','02:00'),950,42,48,'K',bk);ic(b,'mute',724,42,24,bk,6);ic(b,'bat',70,42,28,bk,5);ic(b,'wifi',150,46,24,bk,6);ic(b,'sig',220,42,24,bk);top=b.img();q=Sheet(1000,200).rr(40,40,920,120,60,(255,)*3);q.text('أ ب',920,96,44,'s',(30,30,34));[ic(q,n,730-k*150,100,28,(30,30,34),6) for k,n in enumerate(('list','table','clip','penc'))];br=soft(q.img(),8,14,.15);q=Sheet(330,190).rr(40,40,250,104,52,(255,)*3);ic(q,'share',220,90,24,(150,150,156),6);ic(q,'dots',115,92,26,(30,30,34),8);pl=soft(q.img(),6,12,.15)
    zz=min(1.34,985/(wm+60));t1=bd[0].t;cam=camf(path(-60,[(s+.27,.32,10),(max(s+.6,t1+.1),.40,40),(max(bd[-1].e,s+.9),max(.2,bd[-1].e-t1-.1),XR-wm/2),(e,max(.1,e-bd[-1].e-.05),XR-wm/2-8)]),mv(60,(s-.05,s+.27,-20,OUT),(s+.25,s+.7,-50+36*(len(bd)-1),IO),(e-.2,e+.02,700,IN)),path(.70,[(s+.27,.32,1.0),(max(s+.6,t1+.1),.40,1+.7*(zz-1)),(max(bd[-1].e,s+.9),max(.2,bd[-1].e-t1-.1),zz),(e,max(.1,e-bd[-1].e-.05),zz*1.03)]),mv(0,(s+.15,s+.65,-5,IO),(s+.7,e,3,LIN)),mv(0,(s+.15,s+.65,4,IO)),mv(0,(s+.15,s+.65,1.5,IO),(s+.7,e,-1,LIN)),2.2)
    c.go(s,-11.5,1.1);[c.snd('pop',s+k*.05,-19,rate=1+.08*k,pan=.4-.2*k) for k in range(5)];[c.typ(l.seq(),-18.5) for l in bd];two and c.word(c.g[0][0]);tz=fit(T0,112,'K',880)
    def draw(t):
        D=blank((255,)*3);v=np.linspace(0,1,H)[:,None];D[:]=(255-10*np.abs(v-.5)[...,None]*2).astype(np.uint8)
        def el(im,x,y,a): u=OUT((t-a)/.32);plane(D,t,im,lambda q:(x,y+50*(1-OUT((q-a)/.32)),0),lambda q:.86+.14*OUT((q-a)/.32),cam=cam,o=clamp((t-a)/.14),blur=5*(1-u))
        a=s-.05;el(top,0,-330,a);el(_cir('back'),412,-220,a+.03);el(_cir('undo'),120,-220,a+.07);el(pl,-90,-220,a+.10);el(_cir('check',(255,)*3,(240,186,20)),-400,-220,a+.14);el(br,0,340+88*(len(bd)-1),a+.12);tx(D,t,T0,tz,(XR,-78,0),'K',(20,20,22),'r',cam,o=clamp((t-(tm or s)+(.1 if tm else .03))/.12),K=1.6);cur=0
        for i,l in enumerate(bd):
            if t>l.t-.12: cur=i
            tx(D,t,typed(l.seq(),t,.08),zs[i],(XR,66+88*i,0),'r',(24,24,28),'r',cam,K=1.7)
        x=typed(bd[cur].seq(),t,.08);n=Y.width(x,zs[cur],'r') if x else 0;q=np.zeros((88,8,4),np.uint8);q[:]=(10,190,246,255);plane(D,t,q,(XR-n-14,68+88*cur,0),1,cam=cam,o=1 if (t*2)%1<.6 or t<bd[-1].e else .15,mb=False);return edge(D,7,540,960,720,860,1.4,.5)
    return draw
# ================================================================ 8) خطوات
BG8=(238,238,239);NX=372
@functools.lru_cache(12)
def _node(n,on,col):
    R=66;p=50;k=R+p;s=Sheet(2*k,2*k)
    if on: s.circ(k,k,R,col);ic(s,n,k,k,34,(255,)*3,7)
    else: s.circ(k,k,R,(236,236,238)).circ(k-2,k-3,R-7,(247,247,248));ic(s,n,k,k,32,(178,178,184),6)
    i=s.img();a=i[...,3]
    if on: m=cv2.GaussianBlur(np.roll(a,8,0),(0,0),14);q=(1-a/255.)[...,None]*(m*.55/255)[...,None];i[...,:3]=(i[...,:3]+q*np.array(bgr(col))).clip(0,255);i[...,3]=(a+q[...,0]*255).clip(0,255);return i
    return soft(i,8,14)
@functools.lru_cache(2)
def _ring(col): return Sheet(240,240).circ(120,120,100,col,1,9).img()
def steps(c):
    s,e=c.s,c.e;G=c.g[:4] if len(c.g)>1 else [[l] for l in c.L[:4]];n=len(G);seq=[[w for l in g for w in l.seq()] for g in G];Ic=(c.o.get('icons') or ['bolt','doc','eye','star'])+['star']*4;col=PAL['accent'];Yk=[(k-(n-1)/2)*240 for k in range(n)];txt=[' '.join(w for w,_,_ in q) for q in seq];z=min(fit(x,64,'s',730) for x in txt);wd=[Y.width(x,z,'s') for x in txt];hh=240*n+60;card=soft(Sheet(1120,hh+80).rr(40,40,1040,hh,130 if n>1 else 90,(252,252,253)).img(),10,16,.07)
    XX=[(s+.32,.36,40)];YY=[(s+.32,.36,-40+Yk[0]*.2)];ZZ=[(s+.32,.36,.98)]
    for k,q in enumerate(seq):
        a=q[0][1];b=q[-1][2];r=NX+80;wm=max(wd[:k+1]);ct=(r+(NX-104-wm))/2;zz=min(1.36,1000/(r-(NX-104-wm)+70));m=max(a+.14,s+.62) if k==0 else a+.02
        XX+=[(m,.36,ct+min(130 if k==0 else 30,wd[k]*.25)),(max(b-.05,m+.15),max(.12,b-m-.06),ct)];YY+=[(m,.36,Yk[k]*.72),(max(b-.05,m+.15),max(.12,b-m-.06),Yk[k]*.76)];ZZ+=[(m,.36,zz*(1.05 if k==0 else 1)),(max(b-.05,m+.15),max(.12,b-m-.06),zz)]
        c.snd('pop',a-.12,-12,rate=.86+.14*k);c.snd('glass',a-.12,-23,rate=.8+.2*k);k and c.snd('sweep',a-.26,-16);c.typ(q,-20.5)
    if n>1 and e-seq[-1][-1][2]>.25: q=seq[-1][-1][2]+.30;XX.append((q,.36,-6));YY.append((q,.36,0));ZZ.append((q,.36,min(1.0,1000/1040)))
    XX.append((e,.05,XX[-1][2]));YY.append((e+.02,.26,900));cam=camf(path(60,XX),path(-620,YY),path(.90,ZZ),mv(0,(s+.28,s+.9,5,IO),(s+1.7,e-.2,-4,LIN)),mv(0,(s+.28,s+.9,3,IO)),mv(0,(s+.28,s+.9,1.2,IO),(s+1.7,e-.2,-1.2,LIN)),2.2);c.snd('slide',s+.04,-13.5);c.go(e-.04,-12.5)
    def draw(t):
        D=blank(BG8);plane(D,t,card,(0,0,0),1,cam=cam)
        for k in range(n-1): plane(D,t,bar(10,150,(226,226,229)),(NX,Yk[k]+120,-1),1,cam=cam);u=EIO(clamp((t-seq[k+1][0][1]+.42)/.36));u>.02 and plane(D,t,bar(10,max(4,int(240*u)),col),(NX,Yk[k]+120*u,-2),1,cam=cam)
        for k,q in enumerate(seq):
            a=q[0][1]-.12;on=SX(clamp((t-a)/.16));plane(D,t,_node(Ic[k],0,col),(NX,Yk[k],-4),1,cam=cam)
            if on>0: plane(D,t,_node(Ic[k],1,col),(NX,Yk[k],-6),lambda q_,a=a:1+.16*math.sin(math.pi*clamp((q_-a)/.30)),cam=cam,o=on);u=(t-a)/.5;0<u<1 and plane(D,t,_ring(col),(NX,Yk[k],-5),.7+1.0*OUT(u),cam=cam,o=(1-u)*.7)
            tx(D,t,typed(q,t),z,(NX-104,Yk[k]-4,-3),'s',(26,26,30),'r',cam,K=1.6)
        return edge(D,6,540,960,740,880,1.4,.52)
    return draw
# ================================================================ 9) نجوم: جملة تتكرر ثم الرد
@functools.lru_cache(2)
def _star(col): n=700;P=[(n/2+q*330*math.cos(a),n/2+q*330*math.sin(a)) for a in np.linspace(0,2*math.pi,241) for q in[(abs(math.cos(a))**.62+abs(math.sin(a))**.62)**(-1/.62)]];return cv2.GaussianBlur(Sheet(n,n).poly(P,col).img(),(0,0),2.2)
def _rows(L,z0,w,wt,gap):
    """كلمات الأسطر في صفوف متوسطة: [(كلمة أو سطر رئيسي، حجم، x، y، وقت، رئيسي)]"""
    R=[];z=min([z0]+[fit(l.plain if not l.madd else l.text,z0*(1.25 if l.key else 1),wt,w)/(1.25 if l.key else 1) for l in L]);h=z*gap;y=-(len(L)-1)/2*h
    for l in L:
        zz=z*(1.25 if l.key else 1)
        if l.key or l.madd: R.append((l.text,zz,0,y,l.t,True,l))
        else:
            q=l.seq();ws=[Y.width(a,zz,wt) for a,_,_ in q];g=.24*zz;x=(sum(ws)+g*(len(q)-1))/2
            for (a,b,_),k in zip(q,ws): R.append((a,zz,x-k/2,y,b,False,l));x-=k+g
        y+=h
    return R
def stars(c):
    s,e=c.s,c.e;two=len(c.g)>1;A=c.g[0] if two else [];B=(c.g[1] if two else c.g[0])[:3];m=B[0].t-.09 if two else s;RA=_rows(A,104,880,'K',1.35) if A else [];RB=_rows(B,150,900,'K',1.35);ln=len(A);J=' '.join(l.plain for l in A);zj=fit(J,104,'K',900) if A else 0;ky=next((r for r in RB[::-1] if r[5]),RB[-1]);kt=ky[4];kw=wid(ky[0],ky[1],'K')*(1.18 if Y.T in ky[0] else 1);kw=min(kw,860);rw=[sum(Y.width(q[0],q[1],'K') for q in RB if q[6] is l)+.24*RB[0][1]*(len(l.W)-1) for l in B if l is not ky[6]];zk=min(1.72,900/(kw+60),940/max(rw+[1]));last_=ky[6] is B[-1];col=c.o.get('color') or PAL['star'];cp=A and c.o.get('copies',True) and A[-1].e+.1<m
    cam=camf(mv(0,(s,m,-10,LIN),(m-.08,m+.14,0,IO),(kt-.22,kt+.10,ky[2]*.8,IO)),mv(-40,(s-.06,s+.3,0,OUT),(kt-.22,kt+.10,ky[3]*.8,IO)),mv(1.0,(s,m,1.05,LIN),(m-.08,m+.12,1.0,IO),(m+.1,max(m+.2,kt-.2),1.04,LIN),(kt-.22,kt+.10,zk,IO),(kt+.05,e,zk*1.05,LIN),(e-.15,e+.03,zk*1.35,IN)),0,0,mv(0,(kt-.22,kt+.12,-2,IO)),1.6);ct=max(A[-1].t,A[0].t+.1) if A else 0
    for i,r in enumerate(RA): c.snd('tick',r[4],-18)
    if cp: [c.snd('paper',ct+.02+k*.045,-19+k*.4,rate=1.1+.06*k,pan=.3*(-1)**k,mx=.16) for k in range(5)]
    c.snd('shimmer',m+.02,-15);[c.snd('pop',m+.02+k*.06,-13.5,rate=.8+.15*k,pan=.4*(-1)**k) for k in range(3)];[c.snd('tick',r[4],-18) for r in RB if r is not ky];c.go(kt-.06,-12.5);c.big(kt,-9);last_ and c.snd('marker',kt+.08,-14)
    def draw(t):
        D=blank(BG8)
        if A and t<m:
            o=1-SX(clamp((t-m+.13)/.12))
            if cp:
                for k in range(1,6):
                    u=OUT((t-ct-.03*k)/.30)
                    if u>0: [tx(D,t,J,zj,(0,sg*(k+.35*(ln-1))*zj*1.22*u,k*26),'K',(150,150,156),cam=cam,o=o*.46*(1-k*.15)*u,mb=False) for sg in(-1,1)]
            for w,z,x,y,a,kf,l in RA: (md(D,t,w,z,'ink',a,99,wid(w,z,'K')*1.2,(x,y,-2),'K',cam,o=o,K=1.2) if kf and l.madd else rise(D,t,l.plain if kf else w,z,x,y,a,'K',(24,24,28),cam,o=o,K=1.2))
            return edge(D,6,540,960,740,880,1.4,.55)
        st=_star(tuple(col))
        for x,y,q0,r0,a,ex in((-430,-560,.98,-50,m,1),(400,600,.86,40,m+.04,1),(ky[2]+kw*.35,ky[3]-150,.15,30,m+.10,0),(ky[2]-kw*.55,ky[3]-190,.26,-30,m+.06,0)):
            S=lambda q:q0*BACK((q-a)/.42)*(1-ex*IO((q-kt+.24)/.26));plane(D,t,st,(x+(x*.5*IO((t-kt+.24)/.3) if ex else 0),y,30 if ex else -20),S,lambda q:(0,0,r0*(1-OUT((q-a)/.7))+6*math.sin(q*2+x)),cam,blur=1)
        for r in RB:
            w,z,x,y,a,kf,l=r
            if r is ky and Y.T not in w: tx(D,t,l.plain if kf else w,z,(x,y,-3),'K',(20,20,24),cam=cam,S=slam(a,.6,.18),o=clamp((t-a+.08)/.07),K=1.9)
            elif kf and l.madd: md(D,t,w,z,'ink',a,99,min(860,wid(w,z,'K')*1.18),(x,y,-2),'K',cam,K=1.7)
            else: rise(D,t,l.plain if kf else w,z,x,y,a,'K',(20,20,24),cam,d=.24,K=1.8)
        u=clamp((t-kt-.06)/.22)*last_;u>0 and plane(D,t,stroke('wave',int(kw*.8),int(u*14),tuple(int(v*.82) for v in col),10),(ky[2],ky[3]+ky[1]*.78,-3),1,cam=cam);return edge(D,6,540,960,740,880,1.4,.55)
    return draw
# ================================================================ 10) جدار مكرر
@functools.lru_cache(12)
def _wline(t,z,c): return spr('   '.join([t]*max(2,int(2600/max(200,Y.width(t,z,'K'))))),z,'K',c)[0]
@functools.lru_cache(1)
def _pap(): return (np.array([240,241,241],np.float32)*(1+.012*fbm(H,W,31,(260,60,3),(1,.4,.25))[...,None])).clip(0,255).astype(np.uint8)
def wall(c):
    s,e=c.s,c.e;L=c.L[:3];J=' '.join(l.plain for l in L);col=c.o.get('color') or PAL['wall'];R=stack(L,770,215,215,1.05,'K');kt=L[-1].t;zr=min(150,fit(J,150,'K',1500));cam=camf(mv(40,(s-.05,s+.35,0,OUT),(s+.35,e,-20,LIN)),0,mv(.62,(s-.03,s+.35,1.0,OUT),(s+.35,max(s+.4,kt),1.03,LIN),(kt-.03,kt+.23,1.12,IO),(kt+.2,e-.1,1.18,LIN),(e-.16,e+.02,1.8,IN)),mv(-6,(s,e,5,LIN)),mv(4,(s,e,-3,LIN)),0,1.6);st=R[-1][3]+R[-1][1]*.98
    c.go(s,-12,1.1);[c.snd('tick',s+.03+k*.028,-25,pan=.5*(-1)**k) for k in range(14)];c.snd('impact',L[0].t,-12,mx=.6);c.word(L[-1]);[c.snd('stamp',kt+.12+k*.08,-17-3*k) for k in range(3)]
    def draw(t):
        D=_pap().copy()
        for k in range(-7,8):
            ak=abs(k);u=clamp((t-s-.018*((ak*5)%7)-.012*ak)/.12)
            if u>0: plane(D,t,_wline(J,zr,(176,178,178) if ak<=2 else (206,208,208) if ak%2 else (218,220,220)),((120 if k%2 else -90)+(-1)**k*(t-s-.5)*70,k*168,ak*16),1,cam=cam,o=u,blur=max(0,(ak-2)*1.5)+8*(1-u))
        for k in(1,0):
            u=clamp((t-kt-.10-.07*k)/.12);l,z,f,y=R[-1];u>0 and tx(D,t,l.plain,z*.62,(0,st+z*.62*(k)*.95-40,-30),'K',col,cam=cam,o=(.62,.32)[k]*u,st=14,sc=(240,241,241))
        for i,(l,z,f,y) in enumerate(R):
            if t<l.t-.12: continue
            w=min(840,wid(l.text,z,'K')*(1.15 if l.madd else 1));plane(D,t,_plate(int(w)+120,int(z*1.1)),(0,y,-44),1,cam=cam,o=clamp((t-l.t+.1)/.08))
            if l.madd: md(D,t,l.text,z,'wal',l.t,99,w,(0,y,-50),'K',cam,K=1.2)
            else: tx(D,t,l.plain,z,(0,y,-50),'K',col,cam=cam,S=slam(l.t,.35),o=clamp((t-l.t+.09)/.07),st=16,sc=(240,241,241),K=1.2)
        return vig(edge(D,15,540,960,620,800,1.2,.34),.42,3.2,540,960,800,1130)
    Y.STYLES['wal']=(tuple(col),None);return draw
@functools.lru_cache(6)
def _plate(w,h): z=np.zeros((h+60,w),np.uint8);cv2.rectangle(z,(50,30),(w-50,h+30),255,-1);m=cv2.GaussianBlur(z,(0,0),22)/255.;return rgba(np.full((h+60,w,3),(241,241,240),np.uint8),m)
# ================================================================ 11) استوديو: عالم الأدوات
def _seq(n,u,N=20):
    f=clamp(u)*(N-1);i=int(f);q=f-i;g=lambda k:art(f'{n}/{k:02d}')
    return g(min(i,N-1)) if q<.04 or i>=N-1 else cv2.addWeighted(g(i),1-q,g(i+1),q,0)
@functools.lru_cache(1)
def _bg11(): d=np.hypot((_GX_-560)/900,(_GY_-820)/1150);v=np.clip(1.15-.95*d,.12,1)[...,None];return (np.array([62,44,20],np.float32)*v+art('wall')[300:300+H,300:300+W].astype(np.float32)*.75).clip(0,255).astype(np.uint8)
def studio(c):
    s,e=c.s,c.e;A=c.g[0][:3];B=c.g[1][:3] if len(c.g)>1 else None;m=B[0].t-.08 if B else 99;kt=B[-1].t if B else A[-1].t;RA=stack(A,800,290,180,1.02);RB=stack(B,800,240,300,.98) if B else [];hb=sum(z for _,z,_,_ in RB);note=c.o.get('note');note=[note] if isinstance(note,str) else note or [];fl=B and c.o.get('flash',True)
    if B: cam=camf(mv(120,(s-.06,s+.33,20,OUT),(s+.4,s+.65,0,IO),(s+.6,m,-14,LIN),(m-.07,m+.21,30,IO),(kt-.07,kt+.17,-30,IO),(kt+.2,e,-50,LIN)),mv(60,(s-.06,s+.33,-10,OUT),(s+.4,m,0,LIN),(m-.07,m+.21,60,IO),(kt-.07,kt+.17,100,IO)),mv(.70,(s-.06,s+.33,.96,OUT),(s+.36,s+.62,1.06,IO),(s+.6,m-.05,1.12,LIN),(m-.07,m+.21,1.03,IO),(kt-.07,kt+.17,1.0,IO),(kt+.17,e-.1,1.08,LIN),(e-.20,e+.02,2.4,IN)),mv(12,(s-.06,s+.38,-2,OUT),(s+.38,m,-7,LIN),(m-.07,m+.29,8,IO),(kt-.07,kt+.27,-9,IO),(kt+.2,e,-13,LIN)),mv(-6,(s-.06,s+.38,1,OUT),(m-.1,m+.3,-3,IO),(kt-.07,kt+.27,4,IO)),mv(5,(s-.06,s+.38,0,OUT),(m-.07,m+.21,-2,IO),(kt-.07,kt+.17,5,IO),(kt+.2,e,7,LIN)),2.4)
    else: cam=camf(mv(120,(s-.06,s+.33,20,OUT),(s+.35,e,-20,LIN)),mv(60,(s-.06,s+.33,-10,OUT)),mv(.70,(s-.06,s+.33,.98,OUT),(s+.33,e-.1,1.12,LIN),(e-.2,e+.02,2.4,IN)),mv(12,(s-.06,s+.38,-2,OUT),(s+.38,e,-8,LIN)),mv(-6,(s-.06,s+.38,1,OUT)),mv(5,(s-.06,s+.38,0,OUT),(s+.4,e,-2,LIN)),2.4)
    c.go(s,-11.5,.85);[c.word(l) for l in A];(lambda l:(c.big(l.t,-9),c.snd('glass',l.t,-20)))(A[-1])
    if B: fl and c.snd('shutter',m,-10.5);c.snd('impact',m+.01,-10);[c.word(l) for l in B];c.go(kt,-12.5,1.1);c.snd('knock',kt+.2,-19,rate=.7)
    Y.STYLES['yel']=(tuple(PAL['pop']),None)
    def draw(t):
        D=_bg11().copy();b=lambda q:math.sin((q-s)*2.4);plane(D,t,art('cd'),lambda q:(-430+10*b(q),-300+30*(1-OUT((q-s)/.5)),240),.60,lambda q:(28+16*b(q),-18,(q-s)*40),cam,blur=3.5);plane(D,t,art('clap_b'),lambda q:(390,20+12*b(q),130),.62,lambda q:(-16+8*b(q),8,7),cam,blur=2.4);k=_seq('cam',.5+.42*math.sin((t-s)*1.3+.4));plane(D,t,k,lambda q:(-390+60*(1-OUT((q-s)/.5)),600+18*b(q),70),.66*960/k.shape[1],lambda q:(0,0,-8+3*b(q)),cam,blur=4)
        wv=lambda q:13*math.cos((q-s)*2.55+.2)*math.exp(-(q-s)*.10);hx=mv(440,(s,s+1.1,350,LIN),((m if B else e)-.1,(m if B else e)+.6,250 if B else 330,IO));im=_seq('hand',.5+.40*math.sin((t-s)*1.9));plane(D,t,im,lambda q:(hx(q),-1240+90*OUT((q-s+.1)/.5),-170),.88*760/im.shape[1],lambda q:(0,0,wv(q)),cam,blur=1.2,anc=(385*im.shape[1]/760,40*im.shape[1]/760))
        up=IO((t-m+.05)/.26) if B else 0;f1=fade(t,kt-.03,.2) if B else 0
        for i,(l,z,f,y) in enumerate(RA):
            key=i==len(RA)-1;o=(1-fade(t,m-.02,.12)) if B and not key else 1-.45*f1
            if o<=.01: continue
            q=1-.40*up if key else 1;yy=lambda t_,y=y,key=key:(0,-110+y+((-190-y+110-30)*IO((t_-m+.05)/.26) if B and key else 0),-20)
            if l.key or l.madd or key: md(D,t,l.text,z,'big',l.t,99,min(790,wid(l.text,z,f)*(1.2 if l.madd else 1)),yy,f,cam,S=lambda t_,key=key:1-.40*IO((t_-m+.05)/.26) if B and key else 1,o=o,blur=2.6*f1)
            else: rise(D,t,l.plain,z,0,-110+y,l.t,f,(250,252,255),cam,o=o,glow=((200,230,255),.5))
        if B:
            for i,(l,z,f,y) in enumerate(RB):
                if t<l.t-.12: continue
                y1=150+y+(40 if len(RB)==1 else 0)
                if l is B[-1]: md(D,t,l.text,z,'yel',l.t,99,min(760,wid(l.text,z,f)*(1.15 if l.madd else 1)),(-46,y1+30,-120),f,cam,S=slam(l.t,.5),rot=(0,0,-3),post=_outl)
                else: md(D,t,l.text,z,'big',l.t,99,min(700,wid(l.text,z,f)*(1.12 if l.madd else 1)),(0,y1-10,-26),f,cam,S=slam(l.t,.3),o=1-.45*f1,blur=3.2*f1)
        for i,x in enumerate(note[:2]): tx(D,t,x,28,(0,700+i*42,40),'r',(170,196,204),cam=cam,o=.8*fade(t,s+.15,.2)*(1-fade(t,e-.25,.15)),maxw=900)
        D=edge(vig(bloom(D,150,30,.45),.50,2.2),9,540,960,760,900,1.4,.45)
        if fl and m-.01<=t<m+.075: D=cv2.addWeighted(255-D,.88,np.full_like(D,0)+np.array([216,226,240],np.uint8),.16,0)
        return D
    return draw
def _outl(im):
    A=im[...,3];e=cv2.GaussianBlur(cv2.dilate(A,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(25,25))),(0,0),.8);o=im.copy();o[...,3]=cv2.max(cv2.max(e,A),cv2.convertScaleAbs(cv2.GaussianBlur(np.roll(e,(16,8),(0,1)),(0,0),10),alpha=.5));return o
# ================================================================ 12) للأمام
@functools.lru_cache(40)
def _dash(w): return bar(w,6,(226,227,231))
def forward(c):
    s,e=c.s,c.e;R=_rows(c.L[:3],150,860,'K',1.3);dive=c.o.get('dive',not c.last);dd=min(.44,max(.26,e-c.L[:3][-1].e-.10));d0=e-dd;cam=camf(mv(90,(s-.06,s+.34,30,OUT),(s+.3,s+.7,0,IO),(s+.6,e,-8,LIN)),0,mv(.8,(s-.06,s+.34,1.0,OUT),(s+.34,e,1.08,LIN)),0,0,0,1.5);c.go(s,-12);[c.snd('big' if r[5] else 'tick',r[4],-13.5 if r[5] else -17) for r in R]
    if dive: c.snd('riser',e-.10,-15);c.snd('impact',e-.03,-9,rate=.9)
    rg=np.random.default_rng(5);DS=[(rg.uniform(-900,900),rg.uniform(120,460),rg.uniform(0,2400),rg.uniform(1800,3600)) for _ in range(26)];pr=mv(0,(s,e+.1,1.0,bez(.5,0,.8,.6)))
    def base(t,ds=True):
        D=blank((255,)*3)
        if ds: [plane(D,t,_dash(int(w)//20*20),(1300-((a+pr(t)*v)%2600),y,60),1,cam=cam,o=.55*clamp((t-s)/.3),mb=False) for y,w,a,v in DS]
        for w,z,x,y,a,kf,l in R: (md(D,t,w,z,'ink',a,99,min(860,wid(w,z,'K')*(1.18 if l.madd else 1)),(x,y,-2),'K',cam,K=1.4) if kf else rise(D,t,w,z,x,y,a,'K',(22,22,26),cam,d=.28,K=1.4))
        return D
    M=[]
    def draw(t):
        D=base(t);u=clamp((t-d0)/(dd*.91))
        if not dive or u<=0: return D
        if not M: m=(base(d0,False)[...,0]<90).astype(np.uint8);d=cv2.distanceTransform(m,cv2.DIST_L2,5)*((_GX_>180)&(_GX_<900));y,x=np.unravel_index(d.argmax(),d.shape);M.extend((float(x),float(y)))
        X,Y_=M;k=math.exp(math.log(150)*u**1.8);D=cv2.warpAffine(D,np.float32([[k,0,X*(1-k)+(540-X)*SX(u)],[0,k,Y_*(1-k)+(960-Y_)*SX(u)]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        if k>5: D=cv2.LUT(gb(D,min(60,k*.55)),np.clip((np.arange(256)-138.)*max(1.6,min(9,k*.35))+128,22,255).astype(np.uint8))
        q=clamp((t-d0-dd*.82)/(dd*.14));return cv2.addWeighted(D,1-q,np.full_like(D,0)+np.array([18,14,4],np.uint8),q,0)
    return draw
# ================================================================ 13) النار
CYN=(60,210,240)
@functools.lru_cache(1)
def _rr13(): return Sheet(1120,940).rr(0,0,1120,940,48,(255,)*3).a[...,3]
def fire_(c):
    import fire as FC
    s,e=c.s,c.e;three=len(c.g)>1;T0=c.g[0] if three else [];M=[l for g in c.g[1:-1] for l in g];Z=c.g[-1];ki=next((i for i,l in enumerate(Z) if l.key),len(Z)-1);M=(M+Z[:ki])[:4];K=Z[ki];tail=Z[ki+1:][:2];seq=[w for l in T0 for w in l.seq()];txt=' '.join(w for w,_,_ in seq);zt=fit(txt,60,'r',960) if seq else 0;wt=Y.width(txt,zt,'r') if seq else 0;off=c.o.get('off',c.next in('clapper',None));kt=K.t;m0=(M[0].t if M else kt)-.1 if seq else s+.05
    w,h=1300,1700;b=Sheet(w,h);DG=(120,150,158);ic(b,'x',1190,110,26,(236,240,242),7);b.text('مسودات',110,110,40,'K',CYN,'l').circ(1168,270,58,(36,48,54));b.text('أنت',1168,266,42,'K',(150,235,120),'c');ic(b,'user',1040,1360,22,DG,4);b.text('أشر لأشخاص',1010,1358,31,'r',DG);ic(b,'doc',760,1360,20,DG,4);b.text('أضف وصفًا',730,1358,31,'r',DG);b.rr(60,1410,1180,2,0,(30,46,52));ic(b,'globe',1190,1462,22,CYN,4);b.text('الكل يقدر يرد',1156,1460,35,'K',CYN).rr(60,1512,1180,2,0,(30,46,52));[ic(b,n,1180-k*92,1580,26,CYN,5) for k,n in enumerate(('img','gif','list','smile','pin'))];b.rr(90,1536,190,88,44,(240,243,245)).text('نشر',185,1576,42,'K',(14,20,24),'c').circ(420,1580,24,(60,80,86),1,5).rr(350,1554,3,52,0,(60,80,86));im=b.img();p=lambda x,y,z=0:(x-650,y-800,z);x0,y0,_=p(600,840)
    if seq: ed=seq[-1][2];zz=min(1.36,1000/(wt+60));cam=camf(mv(420,(s-.05,s+.30,430-min(wt,520)/2,OUT),(s+.30,max(s+.5,ed),430-wt/2,SOFT),(m0-.22,m0+.10,0,IO),(m0+.1,kt-.15,-14,LIN),(kt-.17,kt+.09,-50,IO)),mv(-360,(s-.05,s+.30,-480,OUT),(s+.35,max(s+.5,ed),-470,LIN),(m0-.22,m0+.10,20,IO),(m0+.1,kt-.15,40,LIN),(kt-.17,kt+.09,52,IO)),mv(2.4,(s-.05,s+.30,1.5,OUT),(s+.30,max(s+.5,ed),zz,SOFT),(m0-.22,m0+.10,.80,IO),(m0+.1,kt-.15,.86,LIN),(kt-.17,kt+.09,1.10,IO),(kt+.1,e-.1,1.22,LIN)),0,0,mv(2,(s-.05,s+.35,0,OUT)),2.0);c.typ(seq,-19)
    else: cam=camf(mv(120,(s-.05,s+.3,0,OUT),(s+.3,kt-.15,-14,LIN),(kt-.17,kt+.09,-50,IO)),mv(-160,(s-.05,s+.3,20,OUT),(kt-.17,kt+.09,52,IO)),mv(1.5,(s-.05,s+.3,.84,OUT),(s+.3,kt-.15,.9,LIN),(kt-.17,kt+.09,1.10,IO),(kt+.1,e-.1,1.22,LIN)),0,0,mv(2,(s-.05,s+.35,0,OUT)),2.0)
    c.snd('firebed',s,-19.5,mx=e-s-(.2 if off else 0),anchor='start');c.go(m0,-12.5,.9);[c.word(l) for l in M];c.snd('fireburst',kt-.05,-12);c.big(kt,-8);[c.word(l) for l in tail];off and c.snd('tvoff',e-.20,-10);kz=360;yb=y0+330;to=e-.22;grp=[]
    for i,l in enumerate(M):                                              # سطرين قصيرين مع بعض، والطويل لحاله
        if grp and len(grp[-1])==1 and not grp[-1][0].key and Y.width(grp[-1][0].plain,128,'k')+wid(l.text,128,'k')*1.2<820: grp[-1].append(l)
        else: grp.append([l])
    def line(D,t,L,y,end,z=128):
        o=1-fade(t,end-.12,.10) if end<98 else 1;ws=[min(700,wid(l.text,z,'k')*(1.28 if l.madd else 1)) for l in L];g=36;tot=sum(ws)+g*(len(L)-1);k=min(1,900/tot);xr=x0+tot*k/2
        for l,w_ in zip(L,ws):
            if t>l.t-.12 and o>0: md(D,t,l.text,z*k,'fire',l.t,99,w_*k,(xr-w_*k/2,y,-14),cam=cam,o=o,S=slam(l.t,.25),dk=.85)
            xr-=(w_+g)*k
    def draw(t):
        D=blank((4,18,24));plane(D,t,im,p(650,850),1,cam=cam)
        if seq: q=typed(seq,t,.08);n=tx(D,t,q,zt,p(1080,272,-2),'r',(196,212,218),'r',cam,K=1.7) or 0;cu=np.zeros((86,7,4),np.uint8);cu[:]=(240,210,60,255);plane(D,t,cu,p(1080-n-14,274,-2),1,cam=cam,o=1 if t<seq[-1][2] or (t*2.2)%1<.55 else 0,mb=False)
        n=(t-s)*30+4;f=FC.fire(n);m=_rr13();plane(D,t,cv2.merge([cv2.multiply(f[...,q],m,scale=1/255) for q in range(3)]+[m]),(x0,y0,-1),1080/1120,cam=cam)
        for i,g in enumerate(grp):
            en=grp[i+1][0].t if i+1<len(grp) else kt+.28;t<en+.02 and line(D,t,g,yb,en)
        if t>kt-.12:
            def inv(M_): A=M_[...,3];v=cv2.convertScaleAbs(255-cv2.resize(FC.fire(n+40),(M_.shape[1],M_.shape[0])),alpha=1.12,beta=6);return cv2.merge([cv2.multiply(v[...,q],A,scale=1/255) for q in range(3)]+[A])
            z=fit(K.text,kz,'k',640 if K.madd else 760);md(D,t,K.text,z,'mask',kt,99,760,(x0,y0-60,-14),cam=cam,S=slam(kt),dur=.22,p0=kt+.02,p1=kt+.44,dk=.62,post=inv)
        if tail: line(D,t,tail,y0+226,99,138)
        D=edge(vig(bloom(D,170,34,.55),.35,2.6,540,960,860,900),7,540,960,760,800,1.4,.5);h_=mv(500,(kt-.19,kt+.11,960,IO))(t) if c.o.get('bars',True) else 960;D[:max(0,int(960-h_))]=0;D[min(H,int(960+h_)):]=0
        if off and t>to:                                                  # إطفاء التلفاز
            u=clamp((t-to)/.16);v=clamp((t-to-.11)/.10);hh=max(4,int(H*(1-OUT(u))*.9));ww=max(6,int(W*(1-IN(v))));q=cv2.resize(D,(ww,hh),interpolation=cv2.INTER_AREA);q=cv2.addWeighted(q,1-.8*u,np.full_like(q,255),.9*u,0);D=np.zeros_like(D);a,b_=960-hh//2,540-ww//2;D[a:a+hh,b_:b_+ww]=q;D=cv2.add(D,cv2.convertScaleAbs(gb(D,16),alpha=2.4*u));D=cv2.add(D,cv2.convertScaleAbs(gb(D,60),alpha=2.2*u))
        return D
    return draw
# ================================================================ 14) كلاكيت: الدعوة
BS=.64;B14=lambda x,y,z=0:((x-750)*BS,(y-575)*BS,z);VC=795-960
@functools.lru_cache(1)
def _label(): w,h=920,120;r=np.random.default_rng(3);return tex(Sheet(w,h).poly([(x,8+r.normal()*3) for x in np.linspace(8,w-8,40)]+[(x,h-8+r.normal()*3) for x in np.linspace(w-8,8,40)],(186,28,24)).img(),7,4)
@functools.lru_cache(1)
def _strip(): s=Sheet(520,560).rr(0,0,520,560,8,(16,16,18));[(s.rr(18+k*50,14,28,30,6,(214,210,200)),s.rr(18+k*50,516,28,30,6,(214,210,200))) for k in range(10)];return s.img()
@functools.lru_cache(1)
def _dust(): z=np.zeros((40,40,4),np.uint8);cv2.circle(z,(20,20),7,(190,210,225,255),-1,cv2.LINE_AA);return cv2.GaussianBlur(z,(0,0),2)
@functools.lru_cache(2)
def _send(on): s=Sheet(130,130).circ(65,65,46,(10,132,255) if on else (206,206,210));ic(s,'send',63,67,22,(255,)*3,6);return s.img()
def clapper(c):
    s,e=c.s,c.e;G=c.g;q1=[w for l in G[0] for w in l.seq()];x1=' '.join(w for w,_,_ in q1);end=G[-1] if len(G)>=3 else None;gap=G[1][:3];lab=[w for l in G[2] for w in l.seq()] if len(G)>=4 else None;x2=' '.join(w for w,_,_ in lab) if lab else '';mid=(q1[0][1]+q1[-1][1])/2;tg=gap[0].t;te=end[0].t if end else max(gap[-1].e+.35,e-1.1);cut_=te-.08;com=c.o.get('comment') or next((l.plain for l in gap[::-1] if l.key),gap[-1].plain);a0=te+.45 if not end or end[-1].e<e-1.2 else end[-1].t-.1;a0=min(a0,e-.95);ta=max(a0+.38,min((end[-1].e if end else a0)+.1,e-.85));tb=ta+.44;ts=min(tb+.16,e-.25)
    ga=mv(0,(tg-.10,tg+.26,14,BACK),(cut_-.12,cut_+.02,0,IN));cam=camf(mv(120,(s-.03,s+.42,150,OUT),(s+.42,mid,110,LIN),(mid-.05,mid+.3,20,IO),(mid+.3,tg-.1,6,LIN),(tg-.12,tg+.26,-60,IO),(tg+.2,cut_,-90,LIN),(cut_,cut_+.42,0,IO)),mv(VC-250,(s-.03,s+.42,-190,OUT),(s+.42,mid,-180,LIN),(mid-.05,mid+.3,130,IO),(mid+.3,tg-.1,150,LIN),(tg-.12,tg+.26,-300,IO),(tg+.2,cut_,-310,LIN),(cut_,cut_+.42,400,IO),(cut_+.4,e,412,LIN)),mv(1.0,(s-.03,s+.42,1.30,OUT),(s+.42,mid,1.36,LIN),(mid-.05,mid+.3,1.06,IO),(mid+.3,tg-.1,1.12,LIN),(tg-.12,tg+.26,1.26,IO),(tg+.2,cut_,1.34,LIN),(cut_,cut_+.42,.80,IO),(cut_+.4,e,.84,LIN)),mv(0,(mid-.05,mid+.35,3,IO),(tg-.1,tg+.4,-3,IO),(cut_,cut_+.5,0,IO)),0,mv(-2,(s-.03,mid,0,OUT),(mid-.05,mid+.35,-1.5,IO),(tg-.1,tg+.3,1.5,IO),(cut_,cut_+.4,0,IO)),2.0)
    z1=min(82,fit(x1,82,'K',840));z2=min(86,fit(x2,86,'K',800)) if lab else 0;hx,hy,_=B14(1430,75);u0=Sheet(W,H).rr(0,0,W,112,0,(0,0,0)).rr(0,1480,W,440,0,(0,0,0));WT=(236,)*3;[ic(u0,n,x,58,28,WT,5) for n,x in(('flash',950),('live',720),('timer',400),('flt',120))];[u0.text(n,x,1545,36,'K' if k==2 else 's',(255,190,50) if k==2 else WT,'c') for k,(n,x) in enumerate((('بطيء',900),('فيديو',726),('صورة',540),('بورتريه',330),('مربع',130)))];u0.rr(880,1660,110,110,14,(40,40,44));ic(u0,'flip',145,1715,40,WT,6);UI=u0.img()
    # سطر خط اليد بين الذراع واللوح
    zg=[118 if l.key or l.madd else 92 for l in gap];wk=['k']*len(gap);wg=[wid(l.text,z,f)*(1.25 if l.madd else 1) for l,z,f in zip(gap,zg,wk)];tw=sum(wg)+30*(len(gap)-1);kg=min(1,560/tw);xg=[];x=218
    for w in wg: xg.append(x-w*kg/2);x-=(w+30)*kg
    RE=_rows(end[:3],150 if end and len(end)==1 else 124 if end and len(end)==2 else 96,840,'K',1.22) if end else [];hE=RE[-1][3]-RE[0][3] if RE else 0;yE=575
    kb=Sheet(960,150).rr(10,10,940,130,65,(250,248,244)).circ(884,75,46,(28,30,34));kb.text('أنت',884,72,34,'K',(150,235,120),'c');kb=kb.img();c.snd('click',s+.02,-15);c.snd('slide',s+.12,-14);c.typ(q1,-19.5);[c.snd('paper',mid+.06+k*.22,-12.5,rate=1+.15*k) for k in(0,1)];c.go(mid+.08,-14.5,1.1);c.snd('clack',tg-.04,-13,rate=.8);c.go(tg+.02,-13)
    for l in gap: (c.snd('marker',l.t-.05,-14),c.snd('impact',l.t,-12.5,mx=.6),c.snd('marker',l.t+.15,-14.5,rate=1.25)) if l.key else c.snd('tick',l.t,-18)
    lab and c.typ(lab,-19.5);c.snd('clack',cut_+.01,-5.5,rate=.85);c.snd('knock',cut_+.01,-8,rate=1.1);c.snd('shutter',cut_+.05,-11);c.snd('impact',cut_+.02,-9);c.go(cut_+.22,-13,.95);[c.snd('big' if r[5] else 'tick',r[4],-15 if r[5] else -19) for r in RE];c.snd('pop',a0+.02,-14.5,rate=1.1);c.typ([(com,ta,tb+.05)],-15.5);c.snd('notify',ts,-9.5);c.snd('impact',ts,-11);c.snd('shimmer',ts+.02,-18)
    def film(D,t,seq,pos,rot,at):
        im=_strip().copy();f=c.film.clip(seq,int((t-at)*15));f=cv2.resize(f,(500,889),interpolation=cv2.INTER_LINEAR)[215:665];im[55:505,10:510,:3]=f;v=lambda q:OUT((q-at)/.36);P=lambda q:(pos[0]+(1-v(q))*140*(1 if pos[0]>0 else -1),pos[1]+(1-v(q))*760,pos[2]);r=lambda q:(0,0,rot+(1-v(q))*18);plane(D,t,_box_sh(520,560),lambda q:(P(q)[0]+10,P(q)[1]+18,pos[2]+6),.56,r,cam);plane(D,t,im,P,.56,r,cam)
    def draw(t):
        D=blank();plane(D,t,art('dark'),(0,0,60),1.25,cam=cam);plane(D,t,small_shadow('clapB',BS,.75),(16,24,4),1,cam=cam);plane(D,t,art('clapB'),(0,0,0),BS,cam=cam);r=lambda q:(0,0,ga(q));plane(D,t,small_shadow('clapS',BS,.6),(hx+10,hy-64,-3),1,r,cam,anc=(1430*BS+60,75*BS+60));plane(D,t,art('clapS'),(hx,hy-86,-6),BS,r,cam,anc=(1430,75));x,y,_=B14(1300,226);u=OUT((t-s-.04)/.22)
        if u>.02:
            w=int(920*u);plane(D,t,_label()[:,920-w:],(x,y,-8),BS*1.12,(0,0,.6),cam,anc=(w,60));q=lab and t>lab[0][1]-.06
            tx(D,t,typed(lab,t,.08) if q else typed(q1,t,.10),z2 if q else z1,(x-(150 if q and z2>80 else 24),y-2,-9),'K',(255,244,232),'r',cam,S=BS*1.12*.93,K=1.5)
        if c.film.clips: [t>a and film(D,t,q,p_,rt,a) for q,p_,rt,a in(((0,2,1),(128,120,-30),6,mid-.02),((3,1,0),(-170,150,-38),-7,mid+.20))]
        o=1-fade(t,cut_-.02,.08)
        if t>tg-.12 and o>0:
            for l,z,w,x_ in zip(gap,zg,wg,xg):
                yy=hy-104-(150-x_)*.045;md(D,t,l.text,z*kg,'chalk',l.t,99,w*kg,(x_,yy,-5),cam=cam,rot=(0,0,3.4),o=o,K=1.6)
                if l.key: u=clamp((t-l.t-.12)/.24);u>0 and plane(D,t,stroke('under',int(w*kg*.95),int(u*14),(214,40,34),8),(x_,yy+62*kg,-5),1,(0,0,3.6),cam,o=o)
        for w,z,x_,y_,a,kf,l in RE: (md(D,t,w,z,'chalk',a,99,min(840,wid(w,z,'K')*(1.15 if l.madd else 1)),(x_,yE+y_,0),'K',cam,K=1.2) if kf else rise(D,t,w,z,x_,yE+y_,a,'K',(250,244,232),cam,d=.3,K=1.2))
        u=OUT((t-a0)/.36);yc=yE+hE/2+RE[-1][1]*.62+110 if end else 640
        if u>0:
            f=lambda q:(0,yc+90*(1-OUT((q-a0)/.36)),0);o=clamp((t-a0)/.14);plane(D,t,kb,f,1,cam=cam,o=o);q=typed([(com,ta,tb+.1)],t,0);tx(D,t,q or 'اكتب تعليقك...',fit(q,60,'K',600) if q else 46,(330,yc-2,-1),'K' if q else 'r',(20,20,22) if q else (140,140,146),'r',cam,o=1 if q else o,K=1.3);k=pop(t,ts,.3,.8) if t>ts-.02 else 1;plane(D,t,_send(t>ts),(-380,yc-2,-2),k,cam=cam,o=o)
        r_=np.random.default_rng(8);[plane(D,t,_dust(),(r_.uniform(-900,900)+20*math.sin(t*.8+i),r_.uniform(-900,1100)-(t-s)*r_.uniform(8,30),-r_.uniform(150,520)),r_.uniform(.3,1.),cam=cam,o=.35,mb=False,blur=2) for i in range(16)]
        D=edge(vig(D,.45,2.4,540,795,860,950),mv(8,(cut_,cut_+.6,1.2,IO))(t),540,795,740,760,1.4,.45);f=clamp((t-s)/.20);D=cv2.convertScaleAbs(D,alpha=f) if f<1 and c.prevname=='fire' else D
        if cut_<=t<cut_+.28: D=cv2.addWeighted(D,1,np.full_like(D,255),.85*(1-(t-cut_)/.28)**2,0)
        D=cv2.add(cv2.multiply(D,cv2.merge([255-UI[...,3]]*3),scale=1/255),UI[...,:3]);sc=max(0,1-abs(t-cut_-.02)/.12);q=Sheet(260,260).circ(130,130,92,(255,)*3,1,9).circ(130,130,76*(1-.14*sc),(255,)*3,.98);plane(D,t,q.a,(0,760,0),1,mb=False)
        if c.film.clips: D[1660:1770,880:990]=cv2.resize(c.film.clip((3,),4),(110,196),interpolation=cv2.INTER_AREA)[43:153]
        return D
    return draw
SCENES=dict(poster=poster,player=player,neon=neon,post=post,phone=phone,night=night,notes=notes,steps=steps,stars=stars,wall=wall,studio=studio,forward=forward,fire=fire_,clapper=clapper)
