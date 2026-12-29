"""توقيت كل كلمة في التسجيل الصوتي. طريقتين:
model  = نموذج تعرّف صوتي مفتوح (Omnilingual ASR من Meta، رخصة Apache 2.0، حوالي 290 ميجا ينزل من GitHub مرة وحدة). أدق.
energy = بدون تنزيل: من السكتات وقوة الصوت وطول كل كلمة. تقريبي، ويحتاج مراجعة."""
import os,re,tarfile,urllib.request
import numpy as np
from media import run
SR=16000;MODEL='sherpa-onnx-omnilingual-asr-1600-languages-300M-ctc-int8-2025-11-12';URL=f'https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{MODEL}.tar.bz2'
CACHE=os.path.expanduser('~/.cache/arabic-motion/')
MARKS=re.compile('[\u064b-\u0652\u0670\u0640]');PUN=re.compile(r'[^\w\u0600-\u06ff]|[؟،؛٪]')
bare=lambda w:PUN.sub('',MARKS.sub('',w))
norm=lambda w:re.sub('[أإآٱ]','ا',bare(w)).replace('ى','ي').replace('ة','ه')
def load(p,sr=SR): return np.frombuffer(run(['-v','error','-i',p,'-f','f32le','-ac','1','-ar',str(sr),'-'],capture_output=True,check=True).stdout,np.float32)
def _model():
    d=CACHE+MODEL+'/'
    if not os.path.exists(d+'model.int8.onnx'):
        os.makedirs(CACHE,exist_ok=True);t=CACHE+'m.tar.bz2';print('ينزل نموذج التوقيت (290 ميجا، مرة وحدة)...',flush=True)
        with urllib.request.urlopen(URL,timeout=60) as r,open(t,'wb') as f:
            while (b:=r.read(1<<20)): f.write(b)
        with tarfile.open(t) as z: z.extractall(CACHE,filter='data')
        os.remove(t)
    return d
def _logits(x):
    import onnxruntime as ort
    d=_model();tok={}
    for l in open(d+'tokens.txt',encoding='utf-8'): l=l.rstrip('\n');i=l.rfind(' ');tok[l[:i]]=int(l[i+1:])
    y=(x-x.mean())/(x.std()+1e-6);return tok,ort.InferenceSession(d+'model.int8.onnx').run(None,{'x':y[None].astype(np.float32)})[0][0].astype(np.float64)
def by_model(x,words):
    tok,L=_logits(x);m=L.max(1,keepdims=True);L=L-m-np.log(np.exp(L-m).sum(1,keepdims=True));dt=len(x)/SR/len(L);ids,own=[],[];sp=tok.get(' ')
    for n,w in enumerate(words):
        for c in bare(w):
            if c in tok: ids.append(tok[c]);own.append(n)
        if n<len(words)-1 and sp is not None: ids.append(sp);own.append(-1)
    e=[0]
    for i in ids: e+=[i,0]
    e=np.array(e);N,T=len(e),len(L)
    if T<len(ids): raise ValueError('التسجيل أقصر من النص')
    V=np.full(N,-1e18);V[0]=L[0,0];V[1]=L[0,e[1]];B=np.zeros((T,N),np.int8);j=np.arange(N);sk=np.zeros(N,bool);sk[2:]=(e[2:]!=0)&(e[2:]!=e[:-2])
    for q in range(1,T):
        c=np.stack([V,np.r_[-1e18,V[:-1]],np.where(sk,np.r_[-1e18,-1e18,V[:-2]],-1e18)]);k=c.argmax(0);V=c[k,j]+L[q,e];B[q]=k
    p=N-1 if V[-1]>V[-2] else N-2;Pt=[p]
    for q in range(T-1,0,-1): p-=int(B[q,p]);Pt.append(p)
    Pt=np.array(Pt[::-1]);O=[]
    for n,w in enumerate(words):
        f=[q for q,p in enumerate(Pt) if p%2 and own[p//2]==n];O.append([w,f[0]*dt,(f[-1]+1)*dt] if f else [w,None,None])
    for i,o in enumerate(O):                                             # أرقام أو لاتيني: نوزعها بين جيرانها
        if o[1] is None: a=O[i-1][2] if i else 0.;b=next((q[1] for q in O[i+1:] if q[1] is not None),len(x)/SR);o[1],o[2]=a+.02,max(a+.1,b-.02)
    return [[w,round(a,2),round(b,2)] for w,a,b in O]
def by_energy(x,words,breaks=()):
    h=SR//50;n=len(x)//h;e=20*np.log10(np.sqrt((x[:n*h].reshape(n,h)**2).mean(1))+1e-6);top=np.percentile(e,95);on=e>max(top-32,np.percentile(e,5)+6);sp=np.cumsum(np.r_[0,on])/50.;w=np.array([max(1.2,len(bare(q))+.6*sum(c in 'اويى' for c in q)) for q in words]);w=w/w.sum()*sp[-1];Lf=np.clip((top-e)/32,0,1);gap=np.zeros(n+1);r=0
    for i in range(n): r=0 if on[i] else r+1;gap[i+1]=r
    for i in range(n-1,-1,-1):
        if gap[i] and gap[i+1]: gap[i]=max(gap[i],gap[i+1])
    Q=np.r_[Lf,1.];best=np.full(n+1,1e18);best[0]=0;M=90;B=np.zeros((len(words),n+1),int)
    for k in range(len(words)):
        nb=np.full(n+1,1e18);br=(k in breaks)
        for d in range(3,M):
            i=np.arange(d,n+1);s=sp[i]-sp[i-d];c=best[i-d]+((s-w[k])/(.35*w[k]+.05))**2+1.2*(1-Q[i])-(.0 if not br else np.minimum(gap[i],25)*.12)-np.minimum(gap[i],8)*.05;m=c<nb[i];nb[i[m]]=c[m];B[k,i[m]]=d
        best=nb
    i=int(np.argmin(best+(sp[-1]-sp)*60));O=[]
    for k in range(len(words)-1,-1,-1):
        a=i-B[k,i];f=[q for q in range(a,i) if on[q]] or [a,i-1];O.append([words[k],round(f[0]/50,2),round((f[-1]+1)/50,2)]);i=a
    return O[::-1]
def align(path,words,breaks=(),method='auto'):
    x=load(path)
    if method!='energy':
        try: return by_model(x,words),'model'
        except Exception as ex:
            if method=='model': raise
            print('النموذج غير متاح هنا، أستخدم الطريقة التقريبية:',str(ex)[:120])
    return by_energy(x,words,set(breaks)),'energy'
