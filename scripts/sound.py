"""المؤثرات الصوتية: كلها تُصنع هنا بالكود، فما عليها حقوق لأحد. صوت جاف بدون صدى.
عندك صوت تفضله؟ ضع ملفه في مجلد sfx داخل المشروع بنفس الاسم (مثل sfx/whoosh.wav) ويُستخدم بداله.
الأسماء: whoosh air sweep riser impact stamp big tick pop click paper slide clack knock shutter tvoff
key marker buzz glass shimmer beep clock notify send firebed fireburst"""
import os,glob
import numpy as np
from media import run
from scipy.signal import butter,sosfilt,lfilter
SR=48000;rng=np.random.default_rng(9);t_=lambda d:np.arange(int(d*SR))/SR;TAU=2*np.pi
def flt(x,f,k='low',o=2): return sosfilt(butter(o,np.array(f)/(SR/2),k,output='sos'),x)
nz=lambda n:rng.normal(size=n)
st=lambda x:np.stack([x,x],1) if x.ndim==1 else x
def pitch(x,r): x=st(x);n=int(len(x)/r);i=np.linspace(0,len(x)-1,n);return np.stack([np.interp(i,np.arange(len(x)),x[:,c]) for c in(0,1)],1)
def load(p): return np.frombuffer(run(['-v','error','-i',p,'-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2).astype(float).copy()
def sweep(d,a,b,q=.6,sh=lambda u:np.sin(np.pi*u**.7)**1.6):
    """هواء يتحرك: ضجيج مفلتر تردده ينتقل من a إلى b"""
    t=t_(d);n=np.stack([nz(len(t)) for _ in(0,1)],1);o=np.zeros_like(n);K=20
    for i in range(K):
        f=a*(b/a)**((i+.5)/K);s,e=int(i*len(t)/K),int((i+1)*len(t)/K);p=max(0,s-1500);o[s:e]=np.stack([flt(n[p:e,c],[f*q,min(f/q,21000)],'band') for c in(0,1)],1)[s-p:]
    k=np.hanning(601);k/=k.sum();return o*np.convolve(sh(t/d),k,'same')[:,None]
def tk(p=1.,big=False):
    t=t_(.16 if big else .09);x=flt(nz(len(t)),[1500*p,6500],'band')*np.exp(-t*(60 if big else 120))*.8+np.sin(TAU*np.cumsum(210*p+240*np.exp(-t*120))/SR)*np.exp(-t*(26 if big else 60))
    if big: x+=1.3*np.sin(TAU*np.cumsum(58+90*np.exp(-t*40))/SR)*np.exp(-t*16)
    return np.tanh(1.6*x)
def impact(d=1.8,f=48,br=1.): t=t_(d);x=1.5*np.sin(TAU*np.cumsum(f+170*np.exp(-t*38))/SR)*np.exp(-t*3.4);n=np.stack([flt(nz(len(t)),[70,2600],'band')*np.exp(-t*11)*1.5+flt(nz(len(t)),3500,'high')*np.exp(-t*34)*.7*br for _ in(0,1)],1);return np.tanh(x[:,None]+n)
def shimmer(d=1.1): t=t_(d);return .3*sum(np.sin(TAU*f*t+rng.uniform(0,6))*np.exp(-t*(2.4+i*.6))*np.minimum(1,t/(.01+.018*i)) for i,f in enumerate((1760,2217,2637,3520,4435,5274)))
def riser(d,lo=300,hi=9000): x=sweep(d,lo,hi,.65,lambda u:u**2.4*np.clip((1-u)/.03,0,1));t=t_(d);return x*.55+(np.sin(TAU*np.cumsum(110*2**(2*(t/d)**2))/SR)*.25*(t/d)**2.4)[:,None]
def _res(d,fs,k,br=3000): t=t_(d);return sum(g*np.sin(TAU*f*t+rng.uniform(0,6))*np.exp(-t*q) for f,g,q in fs)+flt(nz(len(t)),br,'high')*np.exp(-t*k)*.6
def _mix(d,*p):
    o=np.zeros((int(d*SR),2))
    for t,x,g in p: x=st(x);i=int(t*SR);m=min(len(x),len(o)-i);o[i:i+m]+=x[:m]*g
    return o
def _click(): return _mix(.12,(0,_res(.05,((2400,.7,160),(4100,.5,220),(820,.4,120)),420),1.),(.045,_res(.04,((3000,.6,220),(5200,.3,260)),500),.45))
def _shutter(): return _mix(.30,(0,_res(.06,((2300,.6,130),(4700,.6,170),(300,.45,70)),110,5200),1.),(.028,sweep(.05,5000,2500,.6),.8),(.082,_res(.07,((1900,.6,120),(3900,.6,160),(230,.45,60)),95,5000),.9),(.12,flt(nz(int(.14*SR)),[2500,9000],'band')*np.exp(-t_(.14)*34),.18))
def _pop(): t=t_(.13);return np.sin(TAU*np.cumsum(170+330*(1-np.exp(-t*48)))/SR)*np.exp(-t*42)*np.minimum(1,t/.0015)+flt(nz(len(t)),3000,'high')*np.exp(-t*380)*.18
def _paper():
    t=t_(.24);x=np.stack([flt(nz(len(t)),[1800,11000],'band') for _ in(0,1)],1);g=np.interp(t,np.linspace(0,.24,40),np.r_[0,rng.uniform(.25,1,38),0]);return x*(g*np.sin(np.pi*np.clip(t/.24,0,1)**.55)**1.2)[:,None]
def _clack(): return _res(.09,((1450,.8,75),(2350,.6,95),(3900,.35,140),(520,.5,60)),300)
def _tvoff(): t=t_(.42);x=np.sin(TAU*np.cumsum(60+5200*np.exp(-t*26))/SR)*np.exp(-t*9)*.8+flt(nz(len(t)),[2500,12000],'band')*np.exp(-t*26)*.7+np.sin(TAU*70*t)*np.exp(-t*12)*.9;return x
def _slide(): t=t_(.34);x=np.stack([flt(nz(len(t)),[900,7500],'band') for _ in(0,1)],1);return x*(np.sin(np.pi*np.clip(t/.34,0,1)**.7)**1.4*(.75+.25*np.sin(TAU*31*t)))[:,None]
def _knock(): return _res(.22,((148,1.,26),(231,.7,34),(412,.5,48),(905,.35,80),(1680,.2,130)),190,1200)
def _marker():
    """قلم عريض على ورق: احتكاك مع صرير خفيف"""
    t=t_(.30);g=np.sin(np.pi*np.clip(t/.30,0,1)**.8)**.7*(.7+.3*np.sin(TAU*17*t+.6));f=1500+620*np.sin(np.pi*t/.30)+90*np.sin(TAU*23*t);return (flt(nz(len(t)),[1100,5200],'band')*.9+.16*np.sin(TAU*np.cumsum(f)/SR)+.07*np.sin(TAU*np.cumsum(f*2.01)/SR))*g
def _keyp(): return _mix(.12,(0,_res(.05,((1850,.5,150),(3350,.45,190),(620,.5,110)),260,2600),1.),(.052,_res(.03,((2500,.4,260),(4300,.25,300)),420),.30))
def _neon(): t=t_(.36);x=np.sign(np.sin(TAU*100*t))*.5+np.sign(np.sin(TAU*200*t+.4))*.3+nz(len(t))*.25;g=np.where(t<.035,.5,np.where(t<.07,.08,np.where(t<.10,1,np.where(t<.13,.4,1))))*np.exp(-np.maximum(0,t-.13)*11);return flt(x*g,[320,5200],'band')
def _glass(d=.9): t=t_(d);return sum(np.sin(TAU*f*t)*np.exp(-t*q)*g for f,q,g in((1180,6,1),(1772,8,.6),(2648,11,.35),(3960,15,.16)))
def _beep(): t=t_(.085);e=np.minimum(1,np.minimum(t/.003,(.085-t)/.004));return (np.sign(np.sin(TAU*1960*t))*.4+np.sin(TAU*1960*t)*.5)*e
def _clock(): return _res(.05,((2100,.7,150),(3600,.5,190),(5200,.25,240)),420)
def _tone(L,d=.7): t=t_(d);return sum(g*(np.sin(TAU*f*np.maximum(t-o,0))+.28*np.sin(TAU*2*f*np.maximum(t-o,0))+.10*np.sin(TAU*3.01*f*np.maximum(t-o,0)))*np.exp(-np.maximum(t-o,0)*k)*np.clip((t-o)/.004,0,1) for f,g,o,k in L)
def _notify(): return _tone(((880,.8,0,9),(1318.5,1.,.085,7),(1760,.35,.085,10)))+0
def _send(): t=t_(.30);return np.sin(TAU*np.cumsum(420+900*np.clip(t/.11,0,1)**1.5)/SR)*np.exp(-t*17)*np.minimum(1,t/.004)+flt(nz(len(t)),[1800,8000],'band')*np.sin(np.pi*np.clip(t/.16,0,1))**2*.28
def _stamp(): return _mix(.40,(0,impact(.4,58,.8),1.),(0,_res(.10,((520,.6,60),(1250,.4,90)),130,1800),.7))
def _firebed(d=9.):
    """نار: هدير وفرقعة"""
    n=int(d*SR);q=np.random.default_rng(4);b=flt(lfilter([1],[1,-.985],q.normal(size=n)),[60,900],'band');b/=np.abs(b).max();lf=.75+.25*np.interp(np.arange(n),np.linspace(0,n,int(d*9)),q.uniform(-1,1,int(d*9)));c=np.zeros(n)
    for p in q.uniform(0,d-.05,int(d*34)): i=int(p*SR);m=int(q.uniform(.002,.012)*SR);c[i:i+m]+=(q.normal(size=m)*np.exp(-np.arange(m)/(m*.3))*q.uniform(.1,1)**2)[:max(0,n-i)]
    c=flt(c,1400,'high');c/=np.abs(c).max();x=b*lf*.62+c*.8;return np.stack([x,np.roll(x,240)],1)
def _burst(): n=int(.9*SR);u=np.linspace(0,1,n);return flt(nz(n)*np.exp(-5*u)*np.minimum(1,14*u),[90,1600],'band')
MAKE=dict(whoosh=lambda:sweep(.55,650,8200,.5,lambda u:np.exp(-((u-.52)/.17)**2)+.12*np.sin(np.pi*u)),air=lambda:sweep(.75,260,2700,.5,lambda u:np.exp(-((u-.58)/.19)**2)+.10*np.sin(np.pi*u))+st(np.sin(TAU*np.cumsum(np.linspace(90,45,int(.75*SR)))/SR)*np.sin(np.pi*np.linspace(0,1,int(.75*SR)))**2)*.12,sweep=lambda:sweep(.30,1500,6200),riser=lambda:riser(.9,300,8000),impact=lambda:impact(.9,46,.5),stamp=_stamp,big=lambda:tk(.8,True),tick=lambda:tk(1.),pop=_pop,click=_click,paper=_paper,slide=_slide,clack=_clack,knock=_knock,shutter=_shutter,tvoff=_tvoff,key=_keyp,marker=_marker,buzz=_neon,glass=_glass,shimmer=shimmer,beep=_beep,clock=_clock,notify=_notify,send=_send,firebed=_firebed,fireburst=_burst)
TRACK=dict(whoosh='moves',air='moves',sweep='moves',riser='moves',impact='hits',stamp='hits',shutter='hits',tvoff='hits',knock='hits',fireburst='hits',big='text',tick='text',firebed='bed')
PEAK={'whoosh','air','sweep','paper','slide','shutter','knock','notify','riser'}
def mix(events,dur,voice=None,shift=0.,out='mix.wav',sfx=None,effects_db=-1.0):
    """يرجع قاموس بالقياسات. القاعدة: الصوت البشري هو الأساس، والمؤثرات تنخفض وقت الكلام"""
    N=int(dur*SR);TR={k:np.zeros((N,2)) for k in('hits','moves','text','objects','bed')};cue=[];C={};r_=np.random.default_rng(5);nt=0
    def S(k):
        if k not in C: f=[p for e in('wav','mp3','m4a','ogg') for p in glob.glob(os.path.join(sfx or '',k+'.'+e))] if sfx else [];C[k]=load(f[0]) if f else st(MAKE[k]())
        return C[k]
    for e in sorted(events,key=lambda e:e['t']):
        k,t,db=e['k'],e['t'],e['db'];rate=e.get('rate',1.);pan=e.get('pan',0.);mx=e.get('mx');tr=TRACK.get(k,'objects')
        if k not in MAKE: raise SystemExit(f'صوت غير معروف: {k}. المتاح: {" ".join(MAKE)}')
        if k=='tick': nt+=1;rate*=1+.10*((nt*7)%5-2);pan=pan or .2*((nt%3)-1)
        if k=='key': t+=float(r_.uniform(-.012,.012));db+=float(r_.uniform(-1.2,1.2));rate*=1+.08*float(r_.uniform(-1,1))
        x=S(k);x=pitch(x,rate) if abs(rate-1)>.01 else x.copy();q=np.convolve((x**2).sum(1),np.ones(480)/480,'same');a=e.get('anchor') or('peak' if k in PEAK else 'on');p=0 if a=='start' else int(q.argmax()) if a=='peak' else int(np.argmax(q>q.max()*.004))
        if mx: b=max(0,p-int(mx*.45*SR)) if a=='peak' else max(0,p-60);x=x[b:b+int(mx*SR)];p-=b
        if k=='firebed': x=np.vstack([x]*(1+int((mx or 1)*SR)//len(x)))[:int((mx or 9)*SR)];x*=np.interp(np.arange(len(x))/SR,[0,.25,max(.3,len(x)/SR-.25),len(x)/SR],[0,.6,1,0])[:,None]
        x/=np.abs(x).max()+1e-9;x*=10**(db/20);x*=np.array([np.cos((pan+1)*np.pi/4),np.sin((pan+1)*np.pi/4)])*1.41;f=min(96,len(x)//4);x[:f]*=np.linspace(0,1,f)[:,None];z=min(2400,len(x)//3);x[-z:]*=np.linspace(1,0,z)[:,None];i=int(t*SR)-p;o=max(0,-i);i=max(0,i);m=min(len(x)-o,N-i)
        if m>0: TR[tr][i:i+m]+=x[o:o+m];cue.append(dict(t=round(t,3),sound=k,db=round(db,1)))
    V=np.zeros((N,2));act=np.zeros((N,1));rms=lambda y:20*np.log10(np.sqrt((y**2).mean())+1e-9)
    if voice:
        v=load(voice);b=int(shift*SR);m=min(len(v),N-b);V[b:b+m]=v[:m];q=np.abs(V).max(1);sp=q>max(.02,.05*q.max());V*=10**((-15.6-rms(V[np.convolve(sp,np.ones(4800),'same')>240]))/20);pk=np.abs(V).max();V=np.tanh(V*.9)/.9 if pk>1 else V;lp=lambda x,ms:lfilter([1-np.exp(-1/(SR*ms/1000))],[1,-np.exp(-1/(SR*ms/1000))],x);act=np.clip(lp(lp((np.abs(V).max(1)>.045).astype(float),25),110)*1.25,0,1)[:,None]
    Z=TR['hits']+TR['moves']*.92+TR['text']+TR['objects']+TR['bed'];mid=np.stack([flt(Z[:,c],[900,4500],'band') for c in(0,1)],1);Z=(Z-mid*.60*act)*(1-.24*act)*10**((effects_db+(0 if voice else 4))/20);X=V+Z;f=int(.25*SR);X[-f:]*=np.linspace(1,0,f)[:,None]
    run(['-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-af','aresample=192000,alimiter=limit=0.86:attack=1.5:release=60:level=0,aresample=48000','-c:a','pcm_s24le',out],input=X.astype(np.float32).tobytes(),check=True)
    a=act[:,0]>.8;return dict(cues=sorted(cue,key=lambda c:c['t']),voice=round(rms(V[a]),1) if a.any() else None,effects=round(rms(Z[a]),1) if a.any() else round(rms(Z),1))
