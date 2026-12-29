#!/usr/bin/env python3
"""الأوامر (المشروع = مجلد فيه storyboard.json):
  python make.py setup                 يتأكد من الأدوات ويثبت الناقص
  python make.py new    PROJECT        ينشئ مجلد مشروع بمثال
  python make.py time   PROJECT [--method auto|model|energy]   توقيت كل كلمة -> words.json
  python make.py plan   PROJECT        الخطة بالثواني + الملاحظات (بدون رندر)
  python make.py sheet  PROJECT        صورة واحدة فيها لقطات من كل مشهد
  python make.py stills PROJECT 3.2 5.9 ...   لقطات عند ثواني محددة
  python make.py render PROJECT [--budget 240]  الرندر الكامل. لو طبع "باقي" أعد نفس الأمر، يكمل من مكانه
  python make.py check  PROJECT        فحص الملف النهائي"""
import sys,os,json,subprocess,hashlib,time,glob,math,shutil
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
try: sys.stdout.reconfigure(encoding='utf-8');sys.stderr.reconfigure(encoding='utf-8')
except Exception: pass
HERE=os.path.dirname(os.path.abspath(__file__))
def setup():
    need=dict(numpy='numpy',cv2='opencv-python-headless',uharfbuzz='uharfbuzz',fontTools='fonttools',scipy='scipy');bad=[]
    for m,p in need.items():
        try: __import__(m)
        except Exception: bad.append(p)
    if bad:
        print('أثبت:',*bad,flush=True)
        for x in([],['--break-system-packages']):
            if subprocess.run([sys.executable,'-m','pip','install','-q',*x,*bad],capture_output=True).returncode==0: break
        else: print('ما قدرت أثبت الأدوات. جرب: pip install',*bad);return 1
    if not shutil.which('ffmpeg'):
        try: import imageio_ffmpeg
        except Exception:
            if not any(subprocess.run([sys.executable,'-m','pip','install','-q',*x,'imageio-ffmpeg'],capture_output=True).returncode==0 for x in([],['--break-system-packages'])): print('ffmpeg غير موجود. ثبته من ffmpeg.org');return 1
    try: import onnxruntime
    except Exception:                                                    # للتوقيت الدقيق فقط، وبدونه يشتغل التقريبي
        for x in([],['--break-system-packages']):
            if subprocess.run([sys.executable,'-m','pip','install','-q',*x,'onnxruntime'],capture_output=True).returncode==0: break
    print('جاهز');return 0
# ---------------------------------------------------------------- قراءة الستوريبورد
LW=dict(post=7,phone=7,notes=7,steps=7,fire=8,clapper=6)               # أقصى كلمات مريحة في السطر
NOJOIN=set('اأإآٱدذرزوؤةىء')
def load(P):
    import voice as V,scenes as S
    B=json.load(open(P+'/storyboard.json',encoding='utf-8'));Sc=[];words=[];err=[]
    for i,q in enumerate(B['scenes']):
        n=q.get('scene')
        if n not in S.SCENES: err.append(f'مشهد {i+1}: الاسم "{n}" غير معروف. المتاح: {" ".join(S.SCENES)}');continue
        T=q.get('text') or [];T=[T] if T and isinstance(T[0],str) else T;G=[]
        if not T: err.append(f'مشهد {i+1} ({n}): بدون نص');continue
        for g in T:
            L=[]
            for t in g:
                key=t.startswith('*') and t.endswith('*') and len(t)>2;t=t.strip('*').strip() if key else t.strip();W=[w for w in t.split() if V.bare(w)]
                if not W: err.append(f'مشهد {i+1}: سطر فاضي');continue
                if '*' in t: err.append(f'مشهد {i+1}: "{t}" النجمتين تكون حول السطر كله. حط الكلمة الرئيسية في سطر لحالها');continue
                if t.count('\u0640')>1 or '\u0640\u0640' in t: err.append(f'مشهد {i+1}: "{t}" فيه أكثر من علامة مد. واحدة تكفي')
                j=t.find('\u0640')
                if j>=0:
                    a=V.MARKS.sub('',t[:j]);b=V.MARKS.sub('',t[j+1:])
                    if not a or a[-1] in NOJOIN or a[-1]==' ' or not b or b[0]==' ' or not '\u0621'<=b[0]<='\u064a': err.append(f'مشهد {i+1}: المد في "{t}" في مكان غلط. لازم يكون بين حرفين متصلين')
                L.append((t,key,len(words),len(words)+len(W)));words+=W
            if sum(l[1] for l in L)>1: err.append(f'مشهد {i+1}: كلمة رئيسية وحدة فقط (بين نجمتين) في كل مجموعة')
            G.append(L)
        if len(G)>S.MAXG[n]: err.append(f'مشهد {i+1} ({n}): {len(G)} مجموعات، والمشهد يقبل {S.MAXG[n]} كحد أقصى');continue
        if n=='clapper' and len(G)<2: err.append(f'مشهد {i+1} (clapper): يحتاج مجموعتين على الأقل: الجملة اللي على الكلاكيت، ثم الكلمة اللي تنكتب بخط اليد');continue
        if n=='post' and q.get('image') and not os.path.exists(q['image'] if os.path.isabs(q['image']) else os.path.join(P,q['image'])): err.append(f'مشهد {i+1}: الصورة غير موجودة: {q["image"]}')
        Sc.append((n,G,{k:v for k,v in q.items() if k not in('scene','text')}))
    if err: raise SystemExit('أصلح الستوريبورد:\n- '+'\n- '.join(err))
    return B,Sc,words
def timing(P,B,words,breaks):
    """-> [[كلمة، بداية، نهاية]] من words.json، أو تقدير لو ما فيه صوت"""
    import voice as V
    f=P+'/words.json'
    if os.path.exists(f):
        T=json.load(open(f,encoding='utf-8'));T=[t[:3] for t in T];a,b=[V.norm(w) for w in words],[V.norm(t[0]) for t in T]
        if a==b: return T
        import difflib;d=[f'النص: {" ".join(words[i:j]) or "-"}   /   words.json: {" ".join(t[0] for t in T[k:l]) or "-"}' for o,i,j,k,l in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if o!='equal'];raise SystemExit('كلمات الستوريبورد غير كلمات words.json. عدّل النص، أو أعد: make.py time\n- '+'\n- '.join(d[:8]))
    if B.get('voice'): raise SystemExit('شغّل أولًا: make.py time '+P)
    t=.35;T=[]
    for i,w in enumerate(words): d=.13+.055*len(V.bare(w));T.append([w,round(t,2),round(t+d,2)]);t+=d+(.34 if i+1 in breaks else .07)
    return T
def plan(P):
    import scenes as S,typo as Y
    B,Sc,words=load(P);ft=B.get('fonts') or {};pth=lambda p:p if not p or os.path.isabs(p) else os.path.join(P,p)
    for k,p in ft.items():
        if p and not os.path.exists(pth(p)): raise SystemExit(f'ملف الخط غير موجود: {p}')
    import engine;engine.EXTRA=os.path.abspath(P)+'/art/'
    bad=set(ft)-{'display','bold','text'}
    if bad: raise SystemExit('fonts يقبل: display (العناوين) وbold (الأسطر) وtext (الصغيرة). غير معروف: '+' '.join(bad))
    Y.set_fonts(pth(ft.get('display')),pth(ft.get('bold')),pth(ft.get('text')));br={L[-1][3] for _,G,_o in Sc for L in G};T=timing(P,B,words,br);sh=max(0.,round(.18-T[0][1],2));T=[[w,a+sh,b+sh] for w,a,b in T];R=[];cuts=[]
    for i,(n,G,o) in enumerate(Sc):
        t=T[G[0][0][2]][1];pv=T[G[0][0][2]-1][2] if i else 0
        cuts.append(0. if i==0 else round(o['start']+sh,3) if 'start' in o else round(max(pv+.01,t-min(.12,max(.02,(t-pv)*.6))),3))
    end=T[-1][2];dur=round(end+B.get('tail',1.75 if Sc[-1][0]=='clapper' else 1.1),2);N=[]
    for i,(n,G,o) in enumerate(Sc):
        s,e=cuts[i],cuts[i+1] if i+1<len(Sc) else dur;g=[[S.Line(t,k,T[a:b]) for t,k,a,b in L] for L in G];m=S.MIN[n][min(len(g),2)-1]
        if e-s<m: N.append(f'مشهد {i+1} ({n}) مدته {e-s:.2f} ث، والمريح {m} ث فأكثر. ادمجه مع اللي بعده أو بدّل المشهد (wall وforward وposter يناسبون الجمل القصيرة)')
        if e-s>(9 if n=='clapper' else 6): N.append(f'مشهد {i+1} ({n}) طويل ({e-s:.1f} ث). قسمه على مشهدين ليبقى الإيقاع سريع')
        for L in g:
            for l in L:
                w=len(l.plain.split())
                if w>(3 if l.key else LW.get(n,4)): N.append(f'مشهد {i+1}: "{l.plain}" طويل على سطر واحد. قسمه')
            if len(L)>3: N.append(f'مشهد {i+1}: {len(L)} أسطر في مجموعة وحدة. ثلاثة تكفي')
            if len(g)>1 and L is not g[-1] and g[g.index(L)+1][0].t-L[0].t<.35: N.append(f'مشهد {i+1}: المجموعة "{L[0].plain}" تمر بسرعة ({g[g.index(L)+1][0].t-L[0].t:.2f} ث). ادمجها مع اللي بعدها')
        R.append((n,s,e,g,o))
    names=[r[0] for r in R];N+=[f'المشهد {n} متكرر {names.count(n)} مرات' for n in sorted(set(names)) if names.count(n)>1 ];md=sum(l.madd for r in R for g in r[3] for l in g);tot=sum(len(g) for r in R for g in r[3])
    if md>max(3,tot*.3): N.append(f'المد على {md} من {tot} سطر. كثرته تضعفه، خله على أهم الكلمات')
    if md==0: N.append('ما فيه أي مد. ضع علامة ـ في كلمتين أو ثلاث مهمة')
    return B,R,dur,sh,N
def film(P):
    from film import Film
    B,R,dur,sh,N=plan(P);return Film(R,dur,os.path.abspath(P),B.get('colors')),B,R,dur,sh,N
def show(R,dur,N):
    for i,(n,s,e,g,o) in enumerate(R): print(f'{i+1:2d}  {s:6.2f} - {e:6.2f}  {n:13s}','  |  '.join(' / '.join(('*'+l.text+'*' if l.key else l.text) for l in L) for L in g))
    print(f'المدة: {dur} ث');[print('! ',n) for n in N]
def sheet(P,ts,out,cols=None,wd=324):
    import cv2,numpy as np
    from engine import imwrite
    F,*_=film(P);I=[]
    for t in ts: im=cv2.resize(F.frame(min(F.nf-1,int(round(t*30)))),(wd,wd*16//9),interpolation=cv2.INTER_AREA);cv2.putText(im,f'{t:.2f}',(8,wd*16//9-10),cv2.FONT_HERSHEY_SIMPLEX,.55,(255,255,255),2);I.append(cv2.copyMakeBorder(im,3,3,3,3,cv2.BORDER_CONSTANT,value=(90,90,90)))
    c=cols or min(7,len(I));I+=[np.zeros_like(I[0])]*(-len(I)%c);os.makedirs(P+'/out',exist_ok=True);imwrite(out,np.vstack([np.hstack(I[i:i+c]) for i in range(0,len(I),c)]));print(out)
_G={}
def _part(a):
    from media import ffmpeg
    P,i,n0,n1,p=a;t=time.time()
    if 'F' not in _G: _G['F']=film(P)[0]
    F=_G['F'];x=subprocess.Popen([ffmpeg(),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv','-pix_fmt','yuv420p','-c:v','libx264','-preset','fast','-crf','20','-maxrate','12M','-bufsize','12M','-video_track_timescale','15360','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-f','mp4',p+'.tmp'],stdin=subprocess.PIPE)
    import cv2
    for n in range(n0,n1): x.stdin.write(cv2.cvtColor(F.frame(n),cv2.COLOR_BGR2RGB).tobytes())
    x.stdin.close();x.wait();os.replace(p+'.tmp',p);return i,time.time()-t
def _clipjob(a):
    P,q,f=a
    if 'F' not in _G: _G['F']=film(P)[0]
    _G['F']._clip(q,f)
def render(P,budget=0):
    import multiprocessing as mp,sound
    from media import run
    t0=time.time();F,B,R,dur,sh,N=film(P);os.makedirs(P+'/out/parts',exist_ok=True);code=hashlib.md5(b''.join(open(f,'rb').read() for f in sorted(glob.glob(HERE+'/*.py')) if os.path.basename(f) not in('make.py','sound.py','voice.py'))).hexdigest();J=[];ch=45;parts=[];X=''.join(f'{f}{os.path.getmtime(f)}' for f in sorted(glob.glob(P+'/art/**/*',recursive=True)+[os.path.join(P,r[4]['image']) for r in R if r[4].get('image')]))
    D=lambda r:json.dumps([r[0],round(r[1],3),round(r[2],3),[[(l.text,l.key,l.t,l.e) for l in g] for g in r[3]],r[4]],ensure_ascii=False)
    for a in range(0,F.nf,ch):
        b=min(F.nf,a+ch);q=[i for i,r in enumerate(R) if r[1]*30<b+1 and r[2]*30>a-1];k=hashlib.md5((code+X+json.dumps([B.get('fonts'),B.get('colors')])+''.join(D(R[i]) for i in (range(len(R)) if any(R[i][0]=='clapper' for i in q) else range(max(0,q[0]-1),min(len(R),q[-1]+2))))+f'{a}{b}{q}').encode()).hexdigest()[:10];p=f'{P}/out/parts/{a:05d}_{k}.mp4';parts.append(p)
        if not os.path.exists(p): J.append((P,a,a,b,p))
    if J:
        n=max(1,min(mp.cpu_count(),8));K=[(P,q,f) for q in range(len(F.src)) for f in range(8) if not os.path.exists(f'{F.P}/out/clips/{F.key}_{q}{f}.jpg')] if any(r[0]=='clapper' for r in R) else []
        if K:
            print('لقطات شريط الكلاكيت',flush=True)
            with mp.get_context('spawn').Pool(n) as pool: pool.map(_clipjob,K,chunksize=2)
        print(f'{len(J)} جزء من {len(parts)}، على {n} معالجات',flush=True);left=len(J);per=0
        with mp.get_context('spawn').Pool(n) as pool:
            it=iter(J);live=[];done=0
            while True:
                while len(live)<n and (not budget or time.time()-t0+per*1.1<budget):
                    j=next(it,None)
                    if j is None: break
                    live.append(pool.apply_async(_part,(j,)))
                if not live: break
                for r in [r for r in live if r.ready()]: i,d=r.get();per=max(per,d);live.remove(r);done+=1;print(f'  {done}/{left}  ({time.time()-t0:.0f} ث)',flush=True)
                time.sleep(.2)
        m=sum(not os.path.exists(p) for p in parts)
        if m: print(f'باقي {m} جزء. أعد نفس الأمر ليكمل');return 2
    v=B.get('voice');v=v and (v if os.path.isabs(v) else os.path.join(P,v));q=sound.mix(F.ev,dur,v,sh,P+'/out/mix.wav',P+'/sfx',B.get('effects_db',-1.0));open(P+'/out/list.txt','w',encoding='utf-8').write(''.join(f"file 'parts/{os.path.basename(p)}'\n" for p in parts));o=P+'/out/film.mp4'
    run(['-v','error','-y','-f','concat','-safe','0','-i',P+'/out/list.txt','-i',P+'/out/mix.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',o],check=True)
    [os.remove(p) for p in glob.glob(P+'/out/parts/*.mp4') if p not in parts];print(f'تم: {o}   |  وقت الكلام: الصوت {q["voice"]} dB، المؤثرات {q["effects"]} dB');return check(P)
def check(P):
    import re
    from media import run
    o=P+'/out/film.mp4';B,R,dur,sh,N=plan(P);want=int(round(dur*30));q=run(['-hide_banner','-nostats','-progress','pipe:1','-i',o,'-af','ebur128=peak=true','-vf','freezedetect=n=0.0005:d=0.25,blackdetect=d=0.25:pix_th=0.04','-f','null','-'],capture_output=True);x=q.stderr.decode('utf-8','ignore');nf=int((re.findall(r'frame=(\d+)',q.stdout.decode('utf-8','ignore')) or [0])[-1]);wh=(re.findall(r'Video:.*?(\d{3,4}x\d{3,4})',x) or ['?'])[0];I=re.findall(r'I:\s+(-?[\d.]+) LUFS',x);K=re.findall(r'Peak:\s+(-?[\d.]+) dBFS',x);bad=[]
    if wh!='1080x1920': bad.append('المقاس')
    if nf!=want: bad.append(f'الإطارات {nf} والمطلوب {want}')
    tail=dur+1
    for nm,rx in(('صورة ثابتة','freeze_start: ([\\d.]+)'),('سواد','black_start:([\\d.]+)')): q=[float(t) for t in re.findall(rx,x) if .4<float(t)<tail];bad+=[f'{nm} عند {q}'] if q else []
    if K and float(K[-1])>-.5: bad.append('ذروة الصوت عالية')
    print(f'{wh}  {nf} إطار  {dur} ث  {os.path.getsize(o)/1e6:.1f} ميجا  |  الصوت {I[-1] if I else "-"} LUFS، الذروة {K[-1] if K else "-"} dB');print('الفحص: '+('سليم' if not bad else 'راجع: '+'، '.join(bad)));return 0
def main(a):
    if not a or a[0] in('-h','--help','help'): print(__doc__);return 0
    c=a[0]
    if c=='setup': return setup()
    if len(a)<2: print(__doc__);return 1
    P=a[1].rstrip('/\\');opt=lambda k,d:a[a.index(k)+1] if k in a else d
    if c=='new':
        os.makedirs(P,exist_ok=True);q=P+'/storyboard.json'
        if os.path.exists(q): print('موجود من قبل:',q);return 1
        shutil.copyfile(HERE+'/../examples/starter.json',q);print('أنشأت',q);return 0
    if c=='time':
        import voice as V
        B,Sc,W=load(P);v=B.get('voice')
        if not v: print('ما فيه voice في storyboard.json، بيكون التوقيت تقديري');return 0
        v=v if os.path.isabs(v) else os.path.join(P,v);T,m=V.align(v,W,{L[-1][3]-1 for _,G,_o in Sc for L in G},opt('--method','auto'));json.dump(T,open(P+'/words.json','w',encoding='utf-8'),ensure_ascii=False,indent=0);print('الطريقة:',m);print('  '.join(f'{w} {s:.2f}' for w,s,e in T));print('تقريبي: راجع الأوقات في words.json' if m=='energy' else 'تم');return 0
    if c=='plan': B,R,dur,sh,N=plan(P);show(R,dur,N);return 0
    if c=='sheet':
        B,R,dur,sh,N=plan(P);ts=[]
        for n,s,e,g,o in R:
            for i,L in enumerate(g): z=(g[i+1][0].t-.14) if i+1<len(g) else e-.30;ts.append(max(s+.05,min(z,max(L[-1].e+.12,z-.25))))
            if len(g)==1 and e-s>1.5: ts.insert(-1,s+(e-s)*.45)
        show(R,dur,N);sheet(P,ts,P+'/out/sheet.jpg');return 0
    if c=='stills': sheet(P,[float(x) for x in a[2:] if not x.startswith('--')],P+'/out/stills.jpg');return 0
    if c=='render': return render(P,float(opt('--budget',0)))
    if c=='check': return check(P)
    print(__doc__);return 1
if __name__=='__main__': sys.exit(main(sys.argv[1:]))
