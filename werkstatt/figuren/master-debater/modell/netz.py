"""Rechnet aus den Formeln in sdf.c die Dreiecksnetze nach m/.
Aufruf: python netz.py [Feinheit] [Teile]   1.0 = voll, 1.5 = schnelle Vorschau"""
import ctypes,numpy as np,sys,time,os
from skimage.measure import marching_cubes
os.chdir(os.path.dirname(os.path.abspath(__file__)));os.makedirs('m',exist_ok=True);L=ctypes.CDLL('./sdf.so');fp=np.ctypeslib.ndpointer(np.float32,flags='C')
L.grid.argtypes=[ctypes.c_int,fp,ctypes.c_float,ctypes.c_int,ctypes.c_int,ctypes.c_int,fp];L.attr.argtypes=[ctypes.c_int,fp,ctypes.c_int,fp];L.setp.argtypes=[ctypes.c_int,ctypes.c_float]
G=np.zeros(6,np.float32);L.init.argtypes=[fp];L.init(G);np.save('m/griff.npy',G)
def netz(t,lo,hi,h,name=None,pid=0,s=0):
    L.setp(pid,s);lo=np.array(lo,np.float32);n=[int(np.ceil((b-a)/h))+1 for a,b in zip(lo,hi)];o=np.empty(n,np.float32);t0=time.time();L.grid(t,lo,h,*n,o)
    V,Fc,_,_=marching_cubes(o,0,spacing=(h,)*3);V=(V+lo).astype(np.float32);a=np.empty(len(V),np.float32);V=np.ascontiguousarray(V);L.attr(t,V,len(V),a)
    if name:np.savez(f'm/{name}.npz',v=V,f=Fc[:,::-1].astype(np.int32),a=a);print(name,n,len(V),round(time.time()-t0,1),flush=True)
    return V,Fc[:,::-1].astype(np.int32),a
if __name__=="__main__":
    q=float(sys.argv[1]) if len(sys.argv)>1 else 1;nur=sys.argv[2].split(',') if len(sys.argv)>2 else None
    T=dict(koerper=(0,(-.80,1.05,-.58),(.80,3.10,.70),.0048),arm_r=(1,(.45,1.10,-.25),(1.22,2.12,1.02),.0042),arm_l=(2,(-1.40,1.10,-.25),(-.45,2.12,1.10),.0042),
     schiene_r=(3,(.62,1.28,.06),(1.12,1.90,.76),.0030),schiene_l=(4,(-1.16,1.22,.06),(-.68,1.76,.76),.0030),tuch=(5,(-.68,1.10,-.52),(.66,2.10,.52),.0044),brosche=(6,(.10,1.62,.12),(.42,1.96,.42),.0024),schein=(7,(-.6,3.2,-.65),(.6,3.62,.5),.0036),
     zahn=(12,(-.32,2.0,.1),(.32,2.32,.5),.0028),sockel=(10,(-1.52,-.44,-1.52),(1.52,.06,1.52),.0085))
    for k,(t,lo,hi,h) in T.items():
        if not nur or k in nur: netz(t,lo,hi,h*q,k)
    if not nur or 'saeule' in nur:
        for i,top in enumerate((5.,2.1,3.4)): netz(11,(-.65,-.13,-.65),(.65,top+.6 if top<4 else 4.6,.65),.022,f'saeule{i}',i,top)
