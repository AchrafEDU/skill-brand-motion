"""الفيلم: يجمع المشاهد على خط زمني واحد، ويعطي كل مشهد ما يحتاجه من المشاهد اللي قبله"""
import os,json,hashlib,functools
import numpy as np,cv2
import engine as E,scenes as S
class Film:
    def __init__(s,R,dur,P,colors=None):
        s.R,s.dur,s.P,s.nf=R,dur,P,int(round(dur*30));bad=set(colors or {})-set(S.PAL)
        if bad: raise SystemExit(f'ألوان غير معروفة: {" ".join(bad)}. المتاح: {" ".join(S.PAL)}')
        S.PAL.update({k:S.E_rgb(v) for k,v in (colors or {}).items()});s.D=[];s.C=[];s._st={};pre=[(i,r[0]) for i,r in enumerate(R) if r[0]!='clapper'];rank=['fire','studio','player','poster','neon','night','phone','stars','post','steps','notes','wall','forward'];s.src=[i for i,n in sorted(pre,key=lambda q:rank.index(q[1]))][:4];s.clips=bool(s.src)
        for i,(n,a,b,g,o) in enumerate(R):
            c=S.Ctx(a,b,g,dict(o),s,i);c.next=R[i+1][0] if i+1<len(R) else None;c.prevname=R[i-1][0] if i else None;c.last=i==len(R)-1;c.o={k:S.E_rgb(v) if k=='color' else v for k,v in o.items()};s.C.append(c);s.D.append(S.SCENES[n](c))
        s.ev=[e for c in s.C for e in c.ev];s.key=hashlib.md5(json.dumps([[r[0],r[1],r[2],[[l.text for l in g] for g in r[3]],r[4]] for r in R]+[str(S.PAL),str(S.Y.FONTS)],ensure_ascii=False).encode()+b''.join(open(f'{E.HERE}/scripts/{q}.py','rb').read() for q in('engine','draw','typo','fire','scenes'))).hexdigest()[:8]
    def path(s,p): return p if os.path.isabs(p) else os.path.join(s.P,p)
    def at(s,t): return next((i for i,r in enumerate(s.R) if t<r[2]-1e-6),len(s.R)-1)
    def frame(s,n): t=n/30;return E.grain(s.D[s.at(t)](t),n)
    def still(s,i):
        if i not in s._st: a,b=s.R[i][1:3];s._st[i]=s.D[i](max(a+(b-a)*.6,b-.36))
        return s._st[i]
    def media(s,i,t): f=getattr(s.D[i],'live',None);return f(t) if f else s.still(i)
    def clip(s,seq,k):
        """لقطات صغيرة من الفيلم نفسه تظهر داخل شريط الصور في مشهد الكلاكيت"""
        q=seq[(max(0,k)//8)%len(seq)]%len(s.src);f=max(0,k)%8;return s._clip(q,f)
    @functools.lru_cache(64)
    def _clip(s,q,f):
        d=s.P+'/out/clips/';p=f'{d}{s.key}_{q}{f}.jpg';im=E.imread(p) if os.path.exists(p) else None
        if im is None: os.makedirs(d,exist_ok=True);a,b=s.R[s.src[q]][1:3];im=cv2.resize(s.D[s.src[q]](min(b-.2,a+(b-a)*.45+f/15)),(360,640),interpolation=cv2.INTER_AREA);t=f'{d}t{os.getpid()}.jpg';E.imwrite(t,im,[cv2.IMWRITE_JPEG_QUALITY,93]);os.replace(t,p)
        return im
