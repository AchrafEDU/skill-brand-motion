"""الرسم: لوحة بأشكال ناعمة، نصوص، كتابة حرف حرف، كلمات بالمد، وأيقونات"""
import math,functools
import numpy as np,cv2
import typo as Y
from engine import *
IV=(250,250,252);BK=(18,18,20)
Y.STYLES.update(big=((252,254,255),((215,238,255),.85)),yel=((255,190,14),None),ink=((24,24,27),None),grn=((9,88,40),None),fire=((255,252,244),((255,150,60),.5)),cream=((250,240,226),((255,190,130),.55)),dim=((104,66,50),None),glow=((214,230,255),((110,160,255),1.0)),chalk=((246,242,232),None),mask=((255,255,255),None))
class Sheet:
    """لوحة شفافة. الألوان (r,g,b) والشفافية o، وline>0 يرسم الحد فقط"""
    def __init__(s,w,h): s.w,s.h=int(w),int(h);s.a=np.zeros((s.h,s.w,4),np.uint8)
    @classmethod
    def of(k,im): s=k(1,1);s.a=opaque(im) if im.shape[2]==3 else im.copy();s.h,s.w=s.a.shape[:2];return s
    def _put(s,fill,x0,y0,x1,y1,c,o):
        x0,y0,x1,y1=max(0,int(x0)-2),max(0,int(y0)-2),min(s.w,int(math.ceil(x1))+2),min(s.h,int(math.ceil(y1))+2)
        if x1<=x0 or y1<=y0: return s
        n=(x1-x0)*(y1-y0);S=4 if n<5e5 else 2;m=np.zeros(((y1-y0)*S,(x1-x0)*S),np.uint8);fill(m,lambda P:np.round((np.asarray(P,float)-[x0,y0])*S*16-8).astype(np.int32),S);m=cv2.resize(m,(x1-x0,y1-y0),interpolation=cv2.INTER_AREA);s._mix(m,x0,y0,c,o);return s
    def _mix(s,m,x0,y0,c,o):
        if o<1: m=cv2.convertScaleAbs(m,alpha=o)
        d=s.a[y0:y0+m.shape[0],x0:x0+m.shape[1]];k=cv2.merge([255-m]*4);C=cv2.merge([cv2.convertScaleAbs(m,alpha=v/255) for v in(*bgr(c),255)]);d[:]=cv2.add(cv2.multiply(d,k,scale=1/255),C)
    def poly(s,P,c,o=1.): P=np.asarray(P,float);return s._put(lambda m,f,S:cv2.fillPoly(m,[f(P)],255,cv2.LINE_8,4),*P.min(0),*P.max(0),c,o)
    @staticmethod
    def _rp(x,y,w,h,r):
        r=max(0,min(r,w/2,h/2));n=max(2,int(r/3)+3) if r else 1;return [(cx+r*math.cos(a),cy+r*math.sin(a)) for cx,cy,q in((x+w-r,y+r,-90),(x+w-r,y+h-r,0),(x+r,y+h-r,90),(x+r,y+r,180)) for a in np.radians(np.linspace(q,q+90,n))]
    def rr(s,x,y,w,h,r,c,o=1.,line=0):
        if not line: return s.poly(s._rp(x,y,w,h,r),c,o)
        k=line/2;A,B=s._rp(x-k,y-k,w+line,h+line,r+k),s._rp(x+k,y+k,w-line,h-line,max(0,r-k))
        def f(m,g,S): cv2.fillPoly(m,[g(A)],255,cv2.LINE_8,4);cv2.fillPoly(m,[g(B)],0,cv2.LINE_8,4)
        return s._put(f,x-k,y-k,x+w+k,y+h+k,c,o)
    def circ(s,x,y,r,c,o=1.,line=0): return s.rr(x-r,y-r,2*r,2*r,r,c,o,line)
    def line(s,P,w,c,o=1.):
        P=np.asarray(P,float);k=w/2
        def f(m,g,S):
            q=g(P);cv2.polylines(m,[q],False,255,max(1,int(round(w*S))),cv2.LINE_8,4)
            for p in(q[0],q[-1]): cv2.circle(m,(int(p[0]),int(p[1])),int(k*S*16),255,-1,cv2.LINE_8,4)
        return s._put(f,*(P.min(0)-k),*(P.max(0)+k),c,o)
    def text(s,t,x,y,z,wt='s',c=(24,22,26),al='r',o=1.,maxw=None):
        if maxw: z=fit(t,z,wt,maxw)
        G,W_=Y.shape(t,wt);u=z/Y.font(wt)[1];x0=x-W_*z if al=='r' else x-W_*z/2 if al=='c' else x;Q=[]
        for g in G:
            op,P=Y._outline(wt,g[0])
            if len(P): Q+=Y._contours(op,np.c_[x0+(P[:,0]+g[2])*u,y+.34*z-(P[:,1]+g[3])*u])
        if not Q: return s
        A=np.vstack(Q);a=max(0,int(A[:,0].min())-3);b=max(0,int(A[:,1].min())-3);w=min(s.w,int(A[:,0].max())+4)-a;h=min(s.h,int(A[:,1].max())+4)-b
        if w<1 or h<1: return s
        s._mix((Y.fill([q-[a,b] for q in Q],w,h)*255).round().astype(np.uint8),a,b,c,o);return s
    def img(s): return s.a.copy()
def cut(s,P,fn_):
    """يرسم fn_ داخل الشكل P فقط"""
    k=Sheet(s.w,s.h);fn_(k);m=Sheet(s.w,s.h).poly(P,(255,255,255)).a[...,3];g=cv2.merge([cv2.multiply(q,m,scale=1/255) for q in cv2.split(k.a)]);s.a=cv2.add(cv2.multiply(s.a,cv2.merge([255-g[...,3]]*4),scale=1/255),g)
# ---------------------------------------------------------------- نص
def fit(t,z,wt,w):
    """يصغّر النص ليدخل في العرض w"""
    a=(Y.least(t,z,wt) if Y.T in t else Y.width(t,z,wt));return z if a<=w else max(8,z*w/a*.995)
def wid(t,z,wt): return Y.least(t,z,wt) if Y.T in t else Y.width(t,z,wt)
@functools.lru_cache(400)
def spr(t,z,wt='K',c=IV,glow=None,st=0,sc=(0,0,0)):
    """نص ثابت -> صورة، وسطها، عرض النص، الهامش"""
    G,W_=Y.shape(t,wt);u=z/Y.font(wt)[1];w=W_*z;pad=int(z*(.95 if glow else .40)+st*2);iw,ih=int(w+2*pad),int(z*1.6+2*pad);Q=[]
    for g in G:
        op,P=Y._outline(wt,g[0])
        if len(P): Q+=Y._contours(op,np.c_[pad+(P[:,0]+g[2])*u,ih/2+.34*z-(P[:,1]+g[3])*u])
    m=Y.fill(Q,iw,ih);out=np.array(bgr(c),np.float32)*m[...,None];al=m.copy()
    if st: d=cv2.GaussianBlur(cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(st*2)+1,)*2)),(0,0),.7);e=d*(1-m);out+=np.array(bgr(sc),np.float32)*e[...,None];al=m+e
    if glow:
        gc,kk=glow
        for sg,g_ in((z*.05,.55),(z*.16,.42),(z*.40,.30)):
            q=max(1,int(sg/3));b=cv2.resize(cv2.GaussianBlur(cv2.resize(m,(max(2,iw//q),max(2,ih//q)),interpolation=cv2.INTER_AREA),(0,0),sg/q),(iw,ih))*g_*kk;x=b*(1-al);out+=np.array(bgr(gc),np.float32)*x[...,None];al=al+x
    return np.clip(np.dstack([out,al*255]),0,255).round().astype(np.uint8),(iw/2,ih/2),w,pad
def _dark(im,z): o=np.zeros_like(im);o[...,3]=cv2.GaussianBlur(cv2.dilate(im[...,3],np.ones((int(z*.10)|1,)*2,np.uint8)),(0,0),z*.10);return o
_dk=functools.lru_cache(60)(lambda *a:_dark(spr(*a)[0],a[1]))
def tx(D,t,s,z,pos,wt='K',c=IV,al='c',cam=CAM0,S=1.,rot=(0,0,0),o=1.,blur=0,glow=None,st=0,sc=(0,0,0),bl='n',mb=True,K=1.,dk=0,maxw=None):
    """نص في الفراغ. al: r يمين، c وسط، l يسار. K دقة إضافية للتقريب. dk ظل أسود خلفه"""
    if not s or o<=.004: return 0
    if maxw: z=fit(s,z,wt,maxw)
    z=round(z,1);im,a,w,pad=spr(s,z*K,wt,c,glow,st*K,sc);ax=({'c':a[0],'r':pad+w,'l':pad}[al],a[1]);q=lambda q_:fn(S)(q_)/K
    if dk: b=_dk(s,z*K,wt,c); h=b.shape;p2=spr(s,z*K,wt,c)[3];plane(D,t,b,pos,q,rot,cam,o*dk,0,({'c':h[1]/2,'r':p2+w,'l':p2}[al],h[0]/2))
    plane(D,t,im,pos,q,rot,cam,o,blur,ax,bl,mb);return w/K
@functools.lru_cache(60)
def madd(t,z,style,a,end,p0,p1,w1,wt,dur): w_=Y.least(t,z,wt);w1=max(w1,w_*1.02);return Y.madd_word(t,z,style,mv(w_,(p0,p1,w1,PULL),(p1-.12,end+.1,w1+z*.08,LIN)),a,end,dur,wt)
def md(D,t,s,z,style,at,end,w,pos,wt='k',cam=CAM0,S=1.,rot=(0,0,0),o=1.,blur=0,p0=None,p1=None,dur=.26,bl='n',K=1.,dk=0,post=None):
    """كلمة تطلع حرف حرف، ولو فيها ـ تتمدد لين توصل العرض w. at وقت النطق"""
    a=round((at-.10)*FPS)/FPS
    if t<a-1e-6 or t>end or o<=.004: return
    n=int(round((t-a)*FPS))
    if Y.T in s:
        z=fit(s,z,wt,w*.97);p0=at+.05 if p0 is None else p0;g=madd(s,round(z*K,1),style,a,round(end,3),round(p0,3),round(p1 or p0+.42,3),round(w*K),wt,dur)
    else: z=fit(s,z,wt,w);g=Y.word(s,round(z*K,1),style,round(min(dur,.07+.035*len(s)),2),wt)
    im=g(n)
    if post: im=post(im)
    q=lambda q_:fn(S)(q_)*g.q/K
    if dk: plane(D,t,_dark(im,z*K),pos,q,rot,cam,o*dk,0,g.anc)
    plane(D,t,im,pos,q,rot,cam,o,blur,g.anc,bl);return g
def pop(t,at,d=.26,s0=.72): u=(t-at)/d;return 0 if u<=0 else s0+(1-s0)*BACK(u)
fade=lambda t,a,d=.12:SX(clamp((t-a)/d))
slam=lambda at,k=.35,d=.2:lambda q:1+k-k*OUT((q-at+.1)/d)                   # تنزل كبيرة وتستقر
def typed(ws,t,lead=.06):
    """نص ينكتب مع النطق. ws=[(كلمة، بداية، نهاية)]"""
    o=''
    for i,(s,a,b) in enumerate(ws):
        a-=lead;b=max(a+.10,b-.10)
        if t<a: break
        o+=(' ' if i else '')+s[:min(len(s),int((t-a)/(b-a)*len(s))+1)]
    return o
def rise(D,t,s,z,x,y,at,wt='K',c=BK,cam=CAM0,al='c',d=.34,dy=70,o=1.,glow=None,K=1.,**k):
    """كلمة تطلع من تحت بنعومة"""
    if t<at-.10: return
    u=OUT((t-at+.10)/d);tx(D,t,s,z,lambda q:(x,y+dy*(1-OUT((q-at+.10)/d)),0),wt,c,al,cam,o=o*clamp((t-at+.13)/.16),blur=6*(1-u),glow=glow,K=K,**k)
@functools.lru_cache(40)
def stroke(kind,w,k,c,th):
    """خط يد يترسم: k من 0 إلى 14. kind: under تحت الكلمة، wave موجة"""
    s=Sheet(w+40,70);u=np.linspace(0,k/14,max(3,k*6))
    if kind=='wave': P=[(w+20-w*a,35+13*math.sin(a*2*math.pi*max(3,w/75))) for a in u];return s.line(P,th,c).img()
    P=[(w+20-w*a,38-14*math.sin(a*2.9)+3*math.sin(a*15)) for a in u];return s.line(P,th,c).img()
@functools.lru_cache(60)
def pill(w,h,c,line=0,fill=None):
    p=14;s=Sheet(w+2*p,h+2*p)
    if fill: s.rr(p,p,w,h,h/2,fill)
    if line or not fill: s.rr(p,p,w,h,min(w,h)/2,c,1,line)
    return s.img()
@functools.lru_cache(60)
def bar(w,h,c): return Sheet(w,h).rr(0,0,w,h,min(w,h)/2,c).img()
# ---------------------------------------------------------------- أيقونات خطية
def ic(s,n,x,y,r,c,w=None,o=1.):
    w=w or r*.17;L=lambda *P:s.line([(x+a*r,y+b*r) for a,b in P],w,c,o);A=lambda cx,cy,q,a0,a1:s.line([(x+(cx+q*math.cos(math.radians(a)))*r,y+(cy+q*math.sin(math.radians(a)))*r) for a in np.linspace(a0,a1,40)],w,c,o);F_=lambda *P:s.poly([(x+a*r,y+b*r) for a,b in P],c,o)
    if n=='heart':
        u=np.linspace(0,2*math.pi,90);X=16*np.sin(u)**3/17;Z=-(13*np.cos(u)-5*np.cos(2*u)-2*np.cos(3*u)-np.cos(4*u))/17;L(*zip(X,Z+.04),(X[0],Z[0]+.04))
    elif n=='heartf': u=np.linspace(0,2*math.pi,90);X=16*np.sin(u)**3/17;Z=-(13*np.cos(u)-5*np.cos(2*u)-2*np.cos(3*u)-np.cos(4*u))/17;F_(*zip(X,Z+.04))
    elif n=='comment': A(0,-.05,.88,50,385);L((.80,.33),(.92,.92),(.56,.63))
    elif n=='repost': L((-.45,-.62),(.62,-.62),(.62,.30));L((.30,.02),(.62,.36),(.94,.02));L((.45,.62),(-.62,.62),(-.62,-.30));L((-.94,-.02),(-.62,-.36),(-.30,-.02))
    elif n=='send': L((-.9,-.72),(.92,-.72),(.02,.88),(-.26,-.02),(-.9,-.72));L((-.26,-.02),(.92,-.72))
    elif n=='play': F_((-.36,-.52),(.58,0),(-.36,.52))
    elif n=='shuffle': L((-.9,-.5),(-.45,-.5),(.45,.5),(.9,.5));L((-.9,.5),(-.45,.5),(-.18,.2));L((.18,-.2),(.45,-.5),(.9,-.5));L((.62,-.78),(.9,-.5),(.62,-.22));L((.62,.22),(.9,.5),(.62,.78))
    elif n=='plus': A(0,0,.92,0,360);L((-.42,0),(.42,0));L((0,-.42),(0,.42))
    elif n=='down': A(0,0,.92,0,360);L((0,-.45),(0,.40));L((-.34,.08),(0,.42),(.34,.08))
    elif n=='dots': [s.circ(x+a*r,y,w*.75,c,o) for a in(-.62,0,.62)]
    elif n=='back': L((-.28,-.62),(.34,0),(-.28,.62))
    elif n=='undo': L((-.42,-.78),(-.82,-.38),(-.42,.02));L((-.82,-.38),(.28,-.38));A(.28,.13,.51,-90,90);L((.28,.64),(-.30,.64))
    elif n=='share': L((-.3,-.18),(-.62,-.18),(-.62,.88),(.62,.88),(.62,-.18),(.3,-.18));L((0,.42),(0,-.88));L((-.32,-.56),(0,-.88),(.32,-.56))
    elif n=='check': L((-.52,.04),(-.14,.44),(.56,-.44))
    elif n=='x': L((-.6,-.6),(.6,.6));L((.6,-.6),(-.6,.6))
    elif n=='bolt': F_((.20,-.95),(-.52,.14),(-.04,.14),(-.20,.95),(.52,-.16),(.04,-.16))
    elif n=='doc': L((-.58,-.86),(.28,-.86),(.60,-.52),(.60,.86),(-.58,.86),(-.58,-.86));[L((-.30,q),(.32,q)) for q in(-.30,.06,.42)]
    elif n=='eye': u=np.linspace(-1,1,40);L(*[(a,-.62*(1-a*a)) for a in u],*[(a,.62*(1-a*a)) for a in u[::-1]]);s.circ(x,y,r*.30,c,o)
    elif n=='star': F_(*[((.95 if k%2==0 else .42)*math.sin(k*math.pi/5),-(.95 if k%2==0 else .42)*math.cos(k*math.pi/5)) for k in range(10)])
    elif n=='bulb': A(0,-.25,.58,130,410);L((-.34,.22),(-.26,.52),(.26,.52),(.34,.22));L((-.20,.80),(.20,.80))
    elif n=='target': A(0,0,.9,0,360);A(0,0,.5,0,360);s.circ(x,y,r*.18,c,o)
    elif n=='money': A(0,0,.9,0,360);L((.28,-.34),(-.10,-.44),(-.30,-.20),(.30,.16),(.12,.44),(-.30,.34));L((0,-.62),(0,.62))
    elif n=='clock': A(0,0,.9,0,360);L((0,-.52),(0,0),(.36,.20))
    elif n=='up': L((-.8,.5),(-.2,-.05),(.15,.25),(.8,-.5));L((.36,-.55),(.8,-.5),(.78,-.06))
    elif n=='sig': [s.rr(x+(-.9+i*.5)*r,y+(.55-.35*(i+1))*r,.34*r,.35*(i+1)*r,.08*r,c,o) for i in range(4)]
    elif n=='wifi': [A(0,.55,q,-137,-43) for q in(.42,.80,1.18)];s.circ(x,y+.52*r,w*.62,c,o)
    elif n=='bat': s.rr(x-1.0*r,y-.48*r,1.8*r,.96*r,.28*r,c,o,w*.7);s.rr(x-.82*r,y-.30*r,1.32*r,.60*r,.14*r,c,o);s.rr(x+.90*r,y-.17*r,.12*r,.34*r,.05*r,c,o)
    elif n=='mute': A(0,-.06,.52,180,360);L((-.52,-.06),(-.52,.28),(-.72,.52),(.72,.52),(.52,.28),(.52,-.06));A(0,.60,.18,0,180);L((-.8,-.85),(.8,.85))
    elif n=='list': [(s.circ(x-.72*r,y+q*r,.20*r,c,o,0 if q<0 else w*.7),L((-.28,q),(.85,q))) for q in(-.45,.45)]
    elif n=='table': s.rr(x-.88*r,y-.68*r,1.76*r,1.36*r,.2*r,c,o,w);[L((-.88,q),(.88,q)) for q in(-.23,.23)];L((0,-.68),(0,.68))
    elif n=='clip': A(-.10,.40,.44,20,180);L((-.54,.40),(-.54,-.36));A(-.20,-.40,.34,180,360);L((.14,-.36),(.14,.32));A(-.10,.32,.24,0,180);L((.32,.40),(.32,-.42))
    elif n=='penc': A(0,0,.92,0,360);L((-.30,.52),(0,-.46),(.30,.52));L((-.18,.20),(.18,.20))
    elif n=='torch': L((-.42,-.86),(.42,-.86),(.42,-.52),(.22,-.20),(.22,.86),(-.22,.86),(-.22,-.20),(-.42,-.52),(-.42,-.86));L((-.42,-.56),(.42,-.56))
    elif n=='camera': s.rr(x-.90*r,y-.50*r,1.8*r,1.22*r,.24*r,c,o);s.poly([(x-.36*r,y-.48*r),(x-.22*r,y-.78*r),(x+.22*r,y-.78*r),(x+.36*r,y-.48*r)],c,o);s.circ(x,y+.10*r,.40*r,(0,0,0),1);s.circ(x,y+.10*r,.26*r,c,o)
    elif n=='flash': F_((.18,-.95),(-.48,.12),(-.04,.12),(-.18,.95),(.48,-.14),(.04,-.14))
    elif n=='live': A(0,0,.30,0,360);A(0,0,.60,0,360);[A(0,0,.92,a,a+16) for a in range(0,360,30)];L((-.8,-.8),(.8,.8))
    elif n=='timer': A(0,0,.88,-60,270);L((0,-.88),(0,-.55));L((0,0),(-.38,-.38))
    elif n=='flt': s.circ(x,y-.30*r,.52*r,c,.95*o);s.circ(x-.34*r,y+.30*r,.52*r,c,.60*o);s.circ(x+.34*r,y+.30*r,.52*r,c,.80*o)
    elif n=='flip': s.rr(x-.95*r,y-.58*r,1.9*r,1.34*r,.26*r,c,o,w);A(0,.10,.36,200,330);A(0,.10,.36,20,150);L((.34,-.32),(.32,-.04),(.06,-.06))
    elif n=='img': s.rr(x-.85*r,y-.75*r,1.7*r,1.5*r,.26*r,c,o,w);s.circ(x-.35*r,y-.26*r,.16*r,c,o);L((-.78,.55),(-.1,-.02),(.36,.42),(.52,.24),(.80,.52))
    elif n=='gif': s.rr(x-.9*r,y-.7*r,1.8*r,1.4*r,.3*r,c,o,w);L((-.42,-.2),(-.42,.25));L((0,-.2),(0,.25));L((.42,.25),(.42,-.2),(.62,-.2))
    elif n=='smile': A(0,0,.88,0,360);A(0,.08,.44,20,160);[s.circ(x+a*r,y-.24*r,w*.62,c,o) for a in(-.3,.3)]
    elif n=='pin': A(0,-.22,.60,140,400);L((-.46,.16),(0,.92),(.46,.16));s.circ(x,y-.22*r,.2*r,c,o,w*.8)
    elif n=='globe': A(0,0,.9,0,360);L((-.9,0),(.9,0));u=np.linspace(-90,90,30);L(*[(.42*math.cos(math.radians(a)),.9*math.sin(math.radians(a))) for a in u]);L(*[(-.42*math.cos(math.radians(a)),.9*math.sin(math.radians(a))) for a in u])
    elif n=='user': A(0,-.40,.40,0,360);A(0,.95,.72,200,340)
    elif n=='note': L((-.30,.55),(-.30,-.70),(.62,-.86),(.62,.36));s.circ(x-.52*r,y+.55*r,.24*r,c,o);s.circ(x+.40*r,y+.38*r,.24*r,c,o)
    elif n=='arrow': L((-.55,0),(.52,0));L((.10,-.46),(.56,0),(.10,.46))
    elif n=='badge':
        s.poly([(x+(.94+.10*math.cos(8*a))*r*math.cos(a),y+(.94+.10*math.cos(8*a))*r*math.sin(a)) for a in np.linspace(0,2*math.pi,120)],c,o);s.line([(x-.40*r,y+.02*r),(x-.10*r,y+.32*r),(x+.42*r,y-.32*r)],r*.20,(255,255,255),o)
    return s
