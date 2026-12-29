"""محرك الفيديو: صور في فراغ ثلاثي الأبعاد أمام كاميرا، مع عمق ميدان وضبابية حركة. numpy وOpenCV فقط، بدون أي برنامج مونتاج.

كل حركة دالة في الزمن t بالثواني. الأصل (0,0,0) هو وسط الشاشة، x لليمين، y لتحت، وz السالب أقرب للكاميرا."""
import os,math,functools
import numpy as np,cv2
cv2.setNumThreads(1)
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));ART=HERE+'/assets/art/'
W,H,FPS=1080,1920,30
EXTRA=None                                                             # مجلد art داخل المشروع: صورة بنفس الاسم تُستخدم بدل الأصلية
clamp=lambda u:max(0.,min(1.,u))
bgr=lambda c:(c[2],c[1],c[0])
# ---------------------------------------------------------------- منحنيات الحركة
def bez(a,b,c,d):
    T=np.linspace(0,1,300);X=3*(1-T)**2*T*a+3*(1-T)*T*T*c+T**3;Y=3*(1-T)**2*T*b+3*(1-T)*T*T*d+T**3
    return lambda u:float(np.interp(clamp(u),X,Y))
OUT=bez(.10,.82,.22,1);IN=bez(.62,0,.90,.30);IO=bez(.72,0,.14,1);EIO=bez(.62,0,.22,1);SOFT=bez(.33,0,.2,1);PULL=bez(.30,0,.15,1);LIN=clamp;SX=lambda u:u*u*(3-2*u)
def BACK(u):
    """يتجاوز الهدف ثم يرجع"""
    u=clamp(u);return 1-math.exp(-6.2*u)*math.cos(8.6*u)*(1-u) if u<1 else 1.
def mv(v,*m):
    """قيمة تتحرك: mv(من, (بداية, نهاية, إلى, منحنى), ...). الحركات تتراكم فيمكن أن تتداخل."""
    def f(t):
        s=p=v
        for q in m:
            d=max(1e-6,q[1]-q[0]);s=s+(q[2]-p)*(q[3] if len(q)>3 else IO)((t-q[0])/d);p=q[2]
        return s
    return f
fn=lambda v:v if callable(v) else(lambda t,v=v:v)
def path(v0,keys):
    """keys = [(وقت الوصول، مدة الحركة، القيمة)]: ينتقل بين القيم، وبين الانتقالات يزحف ببطء فما يوقف أبدًا"""
    M=[];p=v0
    for i,(t,d,v) in enumerate(keys): M.append((t-d,t,v,IO if i else OUT))
    return mv(v0,*M)
# ---------------------------------------------------------------- الصور
def imread(p): return cv2.imdecode(np.fromfile(p,np.uint8),cv2.IMREAD_UNCHANGED) if os.path.exists(p) else None   # يشتغل حتى لو اسم المجلد عربي على ويندوز
def imwrite(p,im,q=None): cv2.imencode(os.path.splitext(p)[1],im,q or [])[1].tofile(p)
def premul(im):
    if im.ndim==2 or im.shape[2]==3: return im
    a=im[...,3];return cv2.merge([cv2.multiply(im[...,i],a,scale=1/255) for i in range(3)]+[a])
@functools.lru_cache(maxsize=160)
def art(name):
    """صورة من assets/art جاهزة للمزج (premultiplied)"""
    p=next((q for q in((EXTRA or '')+name+e for e in('.webp','.png','.jpg')) if EXTRA and os.path.exists(q)),ART+name+'.webp');im=imread(p)
    if im is None: raise FileNotFoundError(p)
    return premul(im)
def blank(c=(0,0,0)): D=np.empty((H,W,3),np.uint8);D[:]=bgr(c);return D
# ---------------------------------------------------------------- الفراغ والكاميرا
F3=1500.
_GY,_GX=np.mgrid[0:H,0:W].astype(np.float32)
def _rot(yaw,pitch,roll):
    a,b,c=[math.radians(v) for v in(yaw,pitch,roll)]
    return np.array([[math.cos(c),-math.sin(c),0],[math.sin(c),math.cos(c),0],[0,0,1]])@np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]])@np.array([[1,0,0],[0,math.cos(b),-math.sin(b)],[0,math.sin(b),math.cos(b)]])
CAM0=lambda t:(0,0,0,0,0,0)
def corners(h,w,anc,p,s,r,cam):
    ax,ay=anc;Q=np.array([[-ax,-ay,0],[w-ax,-ay,0],[w-ax,h-ay,0],[-ax,h-ay,0]],float)*s@_rot(*r).T+np.array(p,float);Q=(Q-np.array(cam[:3],float))@_rot(*cam[3:]);z=F3+Q[:,2]
    if z.min()<130: return None
    k=F3/z;return np.c_[W/2+Q[:,0]*k,H/2+Q[:,1]*k].astype(np.float32)
def plane(D,t,im,pos,s=1.,rot=(0,0,0),cam=CAM0,o=1.,blur=0,anc=None,bl='n',mb=True):
    """يرسم صورة شفافة في الفراغ فوق D. pos وs وrot أرقام أو دوال في الزمن. rot=(يمين/يسار، فوق/تحت، دوران). bl: n عادي، a إضافة ضوء"""
    if o<=.004 or im is None: return
    P=pos if callable(pos) else (lambda t:pos);S=fn(s);R=rot if callable(rot) else (lambda t:rot);h,w=im.shape[:2];anc=anc or(w/2,h/2);f=lambda q:corners(h,w,anc,P(q),S(q),R(q),cam(q));c=f(t)
    if c is None: return
    C_=[c]
    if mb:
        a,b=f(t-.28/FPS),f(t+.28/FPS)
        if a is not None and b is not None:
            d=np.abs(a-b).max()
            if d>5: C_=[q for q in(f(t+u/FPS) for u in np.linspace(-.28,.28,int(min(25,math.ceil(d/(3 if h*w<4e5 else 6))+1)))) if q is not None]
    A_=np.vstack(C_);m=int(3*blur)+2;x0,y0=max(0,int(A_[:,0].min())-m),max(0,int(A_[:,1].min())-m);x1,y1=min(W,int(A_[:,0].max())+m+1),min(H,int(A_[:,1].max())+m+1)
    if x1-x0<2 or y1-y0<2: return
    if im.ndim==3 and im.shape[2]==3 and bl=='n' and not all(cv2.pointPolygonTest(q,p,False)>=0 for q in C_ for p in((0.,0.),(W,0.),(W,H),(0.,H))): im=opaque(im)   # صورة بدون شفافية وحوافها ظاهرة
    q=max(np.linalg.norm(c[1]-c[0])/w,np.linalg.norm(c[3]-c[0])/h)
    while q<.55 and min(im.shape[:2])>16: im=cv2.resize(im,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA);q*=2
    hf=.5 if len(C_)>13 else 1
    if hf<1: im=cv2.resize(im,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
    hh,ww=im.shape[:2];src=np.float32([[0,0],[ww,0],[ww,hh],[0,hh]]);G=[cv2.warpPerspective(im,cv2.getPerspectiveTransform(src,(q-np.float32([x0,y0]))*hf),(max(1,int((x1-x0)*hf)),max(1,int((y1-y0)*hf))),flags=cv2.INTER_LINEAR) for q in C_]
    if len(G)>1: acc=np.zeros(G[0].shape,np.float32);[cv2.accumulate(g,acc) for g in G];g=cv2.convertScaleAbs(acc,alpha=1/len(G))
    else: g=G[0]
    if hf<1: g=cv2.resize(g,(x1-x0,y1-y0),interpolation=cv2.INTER_LINEAR)
    if blur>.6: k=max(1,int(blur/3));z=g.shape;g=cv2.resize(cv2.GaussianBlur(cv2.resize(g,(max(2,z[1]//k),max(2,z[0]//k)),interpolation=cv2.INTER_AREA),(0,0),blur/k),(z[1],z[0])) if k>1 else cv2.GaussianBlur(g,(0,0),blur)
    _blend(D[y0:y1,x0:x1],g,clamp(o),bl)
def _blend(d,g,o,b):
    if g.shape[2]==3:
        if b=='a': cv2.add(d,g if o>.997 else cv2.convertScaleAbs(g,alpha=o),dst=d)
        elif o>.997: d[:]=g
        else: d[:]=cv2.addWeighted(d,1-o,g,o,0)
        return
    if o<.997: g=cv2.convertScaleAbs(g,alpha=o)
    c=g[...,:3]
    if b=='a': d[:]=cv2.add(d,c);return
    d[:]=cv2.add(cv2.multiply(d,cv2.cvtColor(255-g[...,3],cv2.COLOR_GRAY2BGR),scale=1/255),c)
def opaque(im): return cv2.merge([*cv2.split(im[...,:3]),np.full(im.shape[:2],255,np.uint8)])
def shake(t,a=2.2,s=0): return a*(math.sin(t*2.1+s)+.6*math.sin(t*3.7+1.3+s)),a*(math.cos(t*1.7+.4+s)+.6*math.sin(t*4.3+2+s))
def camf(x,y,z,yaw=0,pitch=0,roll=0,sh=2.):
    """كاميرا: x,y النقطة اللي تطالعها، z مقدار التقريب (1 = طبيعي)، ورعشة يد خفيفة"""
    x,y,z,yaw,pitch,roll=[fn(v) for v in(x,y,z,yaw,pitch,roll)]
    def f(t): a,b=shake(t,sh);k=max(.05,z(t));return x(t)+a/k,y(t)+b/k,F3-F3/k,yaw(t),pitch(t),roll(t)
    return f
# ---------------------------------------------------------------- عدسة وضوء
scr=lambda D,g:255-cv2.multiply(255-D,255-g,scale=1/255)
def gb(D,s):
    if s<.6: return D
    k=max(1,min(8,int(s/2)));q=cv2.resize(D,(W//k,H//k),interpolation=cv2.INTER_AREA) if k>1 else D;q=cv2.GaussianBlur(q,(0,0),s/k);return cv2.resize(q,(W,H),interpolation=cv2.INTER_LINEAR) if k>1 else q
@functools.lru_cache(12)
def _em(cx,cy,rx,ry,p,lo): d=np.sqrt(((_GX-cx)/rx)**2+((_GY-cy)/ry)**2);m=np.clip((d-lo)/(1-lo),0,1)**p;return m.astype(np.float32),(1-m).astype(np.float32)
def edge(D,s=9,cx=540,cy=960,rx=700,ry=900,p=1.4,lo=.45):
    """الأطراف تطلع من التركيز مثل عدسة حقيقية"""
    if s<.6: return D
    m,i=_em(cx,cy,rx,ry,p,lo);return cv2.blendLinear(D,gb(D,s),i,m)
@functools.lru_cache(12)
def _vg(k,p,cx,cy,rx,ry): d=np.sqrt(((_GX-cx)/rx)**2+((_GY-cy)/ry)**2);v=np.clip(1-k*np.clip(d,0,1.4)**p,0,1);return cv2.merge([(v*255).astype(np.uint8)]*3)
def vig(D,k=.5,p=2.4,cx=540,cy=960,rx=900,ry=1250): return cv2.multiply(D,_vg(k,p,cx,cy,rx,ry),scale=1/255)
def bloom(D,th=150,s=22,k=.5):
    """المناطق الساطعة تتوهج"""
    q=cv2.resize(D,(W//4,H//4),interpolation=cv2.INTER_AREA);q=cv2.subtract(q,(th,th,th,0));q=cv2.GaussianBlur(q,(0,0),s/4);return cv2.add(D,cv2.convertScaleAbs(cv2.resize(q,(W,H)),alpha=k*255/(255-th)))
_N=[]
def grain(D,n):
    if not _N:
        r=np.random.default_rng(3)
        for _ in range(7): g=cv2.GaussianBlur(r.normal(size=(H+64,W+64)).astype(np.float32),(0,0),.75);g=g/g.std()*4.0;_N.append(cv2.cvtColor(np.clip(g+128,0,255).astype(np.uint8),cv2.COLOR_GRAY2BGR))
    q=np.random.default_rng(n);x,y=q.integers(0,64,2);return cv2.addWeighted(D,1,_N[n%7][y:y+H,x:x+W],1,-128)
def fbm(h,w,seed,sc=(200,80,30,10),am=(1,.6,.35,.2)):
    """ضجيج ناعم متدرج"""
    r=np.random.default_rng(seed);o=np.zeros((h,w),np.float32)
    for s,a in zip(sc,am): q=cv2.GaussianBlur(r.normal(size=(int(h/s)+6,int(w/s)+6)).astype(np.float32),(0,0),1.);q/=q.std();o+=a*cv2.resize(q,(w,h),interpolation=cv2.INTER_CUBIC)
    return o/o.std()
def tex(im,k=5,seed=1):
    """ملمس ورق خفيف"""
    r=np.random.default_rng(seed);h,w=im.shape[:2];n=cv2.resize(cv2.GaussianBlur(r.normal(size=(h//4,w//4)).astype(np.float32),(0,0),6),(w,h))*22+cv2.GaussianBlur(r.normal(size=(h,w)).astype(np.float32),(0,0),.8)*1.6;o=im.astype(np.float32);o[...,:3]+=np.clip(n*k/5,-9,4)[...,None]*(o[...,3:]/255);o[...,:3]=np.minimum(o[...,:3],o[...,3:]);return o.clip(0,255).round().astype(np.uint8)
def rgba(b,a): return np.dstack([(b.astype(np.float32)*a[...,None]).clip(0,255),a*255]).astype(np.uint8)
def shadow_of(im,blur=14,pad=60,o=.62):
    """ظل بنفس شكل الصورة"""
    m=cv2.GaussianBlur(cv2.copyMakeBorder(im[...,3],pad,pad,pad,pad,cv2.BORDER_CONSTANT),(0,0),blur);z=np.zeros(m.shape+(4,),np.uint8);z[...,3]=cv2.convertScaleAbs(m,alpha=o);return z
def soft(im,dy=8,blur=14,o=.16):
    """ظل خفيف داخل نفس الصورة، للأزرار والبطاقات البيضاء"""
    a=im[...,3];z=im.copy();z[...,3]=np.maximum(a,cv2.convertScaleAbs(cv2.GaussianBlur(np.roll(a,dy,0),(0,0),blur),alpha=o));return z
