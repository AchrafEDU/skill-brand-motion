"""النار: محاكاة سائل محسوبة مسبقًا (حرارة 0..255 في assets/art/fire) تتلوّن هنا، مع خشب يحترق وشرر"""
import math,functools
import numpy as np,cv2
from engine import art
N=150
_x=np.linspace(0,1,256);LUT=np.stack([np.interp(_x,[0,.10,.28,.5,.72,.9,1],v) for v in([4,6,10,22,66,138,206],[4,10,42,112,178,224,246],[8,44,150,232,255,255,255])],1).astype(np.uint8).reshape(256,1,3)
_q=np.random.default_rng(9);SP=[(_q.uniform(0,1),_q.uniform(0,1),_q.uniform(.5,1.4),_q.uniform(0,6.3),_q.uniform(1.0,2.6)) for _ in range(46)]
@functools.lru_cache(12)
def _strip(k): i=art(f'fire/strip{k}');return i if i.ndim==2 else i[...,0].copy()   # كل ملف فيه 15 إطار فوق بعض
def _T(n):
    """150 إطار تتكرر بدون قفزة"""
    n=int(n)%N;g=lambda k:_strip(k//15)[k%15*454:(k%15+1)*454];a=g(n)
    return a if n>14 else cv2.addWeighted(a,n/15,g(N-15+n),1-n/15,0) if n<N-15 else a
@functools.lru_cache(2)
def _crack(w,h):
    q=np.random.default_rng(2);a=cv2.resize(cv2.GaussianBlur(q.normal(size=(h//10,w//5)).astype(np.float32),(0,0),1.6),(w,h),interpolation=cv2.INTER_CUBIC);a/=a.std();b=cv2.resize(cv2.GaussianBlur(q.normal(size=(h//40,w//40)).astype(np.float32),(0,0),1.0),(w,h),interpolation=cv2.INTER_CUBIC);b/=b.std();return np.clip(1-np.abs(a)/.13,0,1)*np.clip(b*.8+.35,0,1)
@functools.lru_cache(2)
def _logs(w,h): m=art('fire/logs');m=m if m.ndim==2 else m[...,0];m=cv2.resize(m,(w,h),interpolation=cv2.INTER_CUBIC).astype(np.float32)/255;return m,np.clip((cv2.GaussianBlur(m,(0,0),5)-.45)*-3.2+1,0,1)*m
def fire(n,w=1120,h=940):
    n=int(n);T=cv2.resize(_T(n),(w,h),interpolation=cv2.INTER_CUBIC).astype(np.float32)/255;T=np.clip(.80*T+.50*cv2.resize(cv2.GaussianBlur(cv2.resize(T,(w//8,h//8),interpolation=cv2.INTER_AREA),(0,0),5.2),(w,h))+.10,0,1);im=cv2.LUT(cv2.merge([(T*255).astype(np.uint8)]*3),LUT).astype(np.float32)
    m,rm=_logs(w,h);wood=np.array([7,9,17],np.float32)+_crack(w,h)[...,None]*np.array([10,62,190],np.float32)*(.65+.35*math.sin(n*.23));rim=rm*(.55+.45*np.sin(n*.31+np.linspace(0,19,w))[None,:]);wood=wood+rim[...,None]*np.array([40,120,255],np.float32)*.95;o=im*(1-m[...,None])+wood*m[...,None];g=cv2.resize(cv2.GaussianBlur(cv2.resize(o,(w//8,h//8),interpolation=cv2.INTER_AREA),(0,0),6),(w,h));o=(o+g*.28).clip(0,255).astype(np.uint8)
    for x,p,s,f,z in SP:
        u=(p+n/30*.55*s)%1;X=int((x*w+math.sin(f+u*9)*26+u*40)%w);Y=int(h*(1.02-u*1.1));cv2.line(o,(X,Y),(int(X-4*math.cos(f+u*9)),Y+int(9*s)),(120,205,255) if z>1.6 else (60,150,255),max(1,int(z)),cv2.LINE_AA)
    return o
