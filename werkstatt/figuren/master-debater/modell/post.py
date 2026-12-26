"""Leuchteffekt, Schärfe und Randabdunklung. Aufruf: python post.py rein.png raus.png"""
import cv2,numpy as np,sys
def post(a,b):
    m=cv2.imread(a)[:,:,:3].astype(np.float32)/255;h,w=m.shape[:2];l=m**2.2;mx=l.max(2,keepdims=True);sat=(mx-l.min(2,keepdims=True))/(mx+1e-4)
    g=l*np.clip((mx-.32)/.4,0,1)*np.clip(sat*2.2,.0,1);bl=sum(k*cv2.GaussianBlur(cv2.resize(g,(w//4,h//4),interpolation=cv2.INTER_AREA),(0,0),w/4*s) for k,s in((.34,.006),(.26,.018),(.18,.05)));l=l+cv2.resize(bl,(w,h),interpolation=cv2.INTER_CUBIC)
    y,x=np.mgrid[0:h,0:w].astype(np.float32);v=1-.42*np.clip(np.hypot((x/w-.5)*1.1,y/h-.48)*1.45-.35,0,1)**1.5;l=l*v[...,None]
    o=np.clip(l,0,1)**(1/2.2);o=np.clip(o+.10*(o-cv2.GaussianBlur(o,(0,0),1.6))*4,0,1);o=o+(o*o*(3-2*o)-o)*.22;cv2.imwrite(b,np.rint(np.clip(o,0,1)*255).astype(np.uint8))
post(*sys.argv[1:3])
