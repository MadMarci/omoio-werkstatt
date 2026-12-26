"""Baut die Szene in Blender und rendert Ansichten nach r_<name>.png.
Aufruf: python szene.py held,gesicht,leib,mikro,seite,hinten,ohr,hand <Höhe> <Samples>"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from basis import *
import warnings;warnings.filterwarnings('ignore')
from netz import netz as sdfnetz
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
R=np.random.default_rng(5);TK=(.008,.80,.56);GLUT=(1.,.19,.012)
s=leer()
# ---------- Material ----------
class N:
    def __init__(z,name):
        z.m=bpy.data.materials.new(name);z.m.use_nodes=True;z.t=z.m.node_tree;z.b=z.t.nodes['Principled BSDF'];z.o=z.t.nodes['Material Output']
        z.p=z.n('ShaderNodeNewGeometry').outputs['Position']
    def n(z,t,e=(),**k):
        a=z.t.nodes.new(t)
        for i,w in k.items(): setattr(a,i,w)
        for i,w in dict(e).items():
            if hasattr(w,'is_output'): z.t.links.new(w,a.inputs[i])
            else: a.inputs[i].default_value=w
        return a
    def noise(z,sc,det=4,ro=.55,dist=0,vec=None): return z.n('ShaderNodeTexNoise',{'Vector':vec or z.p,'Scale':sc,'Detail':det,'Roughness':ro,'Distortion':dist}).outputs[0]
    def ramp(z,w,a,b,x=0.,y=1.): return z.n('ShaderNodeMapRange',{0:w,1:a,2:b,3:x,4:y},interpolation_type='SMOOTHSTEP').outputs[0]
    def r(z,op,a,b=0.): return z.n('ShaderNodeMath',{0:a,1:b},operation=op,use_clamp=False).outputs[0]
    def mix(z,f,a,b):
        c=lambda q:q if hasattr(q,'is_output') else (*q,1)
        return z.n('ShaderNodeMix',{0:f,6:c(a),7:c(b)},data_type='RGBA').outputs[2]
    def attr(z,n): return z.n('ShaderNodeAttribute',attribute_name=n).outputs['Fac']
    def ao(z,d,ns=6): return z.n('ShaderNodeAmbientOcclusion',{'Distance':d},samples=ns).outputs['AO']
    def spitz(z): return z.n('ShaderNodeNewGeometry').outputs['Pointiness']
    def bump(z,h,st,di=.01): return z.n('ShaderNodeBump',{'Height':h,'Strength':st,'Distance':di}).outputs['Normal']
    def set(z,**k):
        for i,w in k.items():
            i=i.replace('_',' ');e=z.b.inputs[i]
            if hasattr(w,'is_output'): z.t.links.new(w,e)
            else: e.default_value=(*w,1) if isinstance(w,tuple) and len(w)==3 and e.type=='RGBA' else w
        return z.m
DUNST=(.0085,.026,.029)
def dunst(z,a=7.5,b=24.,m=1.):
    vd=z.n('ShaderNodeCameraData').outputs['View Distance'];mi=z.n('ShaderNodeMixShader',{0:z.ramp(vd,a,b,0.,m),1:z.b.outputs[0],2:z.n('ShaderNodeEmission',{'Color':(*DUNST,1),'Strength':1.}).outputs[0]});z.t.links.new(mi.outputs[0],z.o.inputs['Surface'])
def stein(name,a,b,dunkel=1.,glut=TK,kraft=3.0,haar=False,fern=False):
    z=N(name);gr=z.noise(2.2,6,.6);c=z.mix(z.ramp(gr,.35,.68),a,b)
    ad=z.r('ABSOLUTE',z.r('SUBTRACT',z.noise(3.1,7,.62,1.4),.5));c=z.mix(z.r('MULTIPLY',z.ramp(ad,.022,.0),.55),c,(.05,.06,.06))
    c=z.mix(z.r('MULTIPLY',z.ramp(z.noise(38,3),.45,.75),.35),c,(.07,.065,.055))
    sp=z.spitz();c=z.mix(z.ramp(sp,.515,.57,0,.75),c,tuple(min(1,q*1.55) for q in b))
    dr=z.r('MULTIPLY',z.ramp(z.ao(.16),.92,.35),z.ramp(z.noise(5,5),.25,.6,.55,1.));c=z.mix(z.r('MINIMUM',z.r('MULTIPLY',dr,.93*dunkel),1.),c,(.012,.014,.012));c=z.mix(z.ramp(sp,.485,.44,0,.85),c,(.010,.012,.010))
    mo=z.r('MULTIPLY',z.ramp(z.noise(3.4,7,.68),.55,.68),z.ramp(z.noise(26,3),.35,.6,.4,1.));c=z.mix(z.r('MULTIPLY',mo,.75),c,(.030,.050,.018))
    if haar: c=z.mix(z.attr('haar'),c,(.010,.020,.021))
    if fern: dunst(z,8.5,20.,.92)
    ri=z.attr('riss');fl=z.ramp(z.noise(4.3,3),.25,.7,.25,1.3)
    h=z.r('ADD',z.r('MULTIPLY',z.noise(55,5,.65),.6),z.r('MULTIPLY',z.noise(210,3),.25))
    return z.set(Base_Color=c,Roughness=z.ramp(gr,.3,.7,.52,.82),Specular_IOR_Level=.38,Normal=z.bump(h,.42,.007),Emission_Color=glut,Emission_Strength=z.r('MULTIPLY',z.r('MULTIPLY',ri,fl),kraft))
def metall(name,basis,patina,pm=.5,glut=GLUT,kraft=0.,rau=(.28,.62)):
    z=N(name);n1=z.noise(7,6,.65);sp=z.spitz();ao=z.ao(.07);p=z.r('MULTIPLY',z.ramp(n1,.62-pm*.35,.72-pm*.15),z.ramp(sp,.56,.50));p=z.r('MAXIMUM',p,z.ramp(ao,.75,.35,0,.95))
    c=z.mix(p,z.mix(z.ramp(z.noise(30,4),.3,.7),basis,tuple(q*.55 for q in basis)),z.mix(z.ramp(z.noise(16,5),.35,.65),patina,tuple(q*.35 for q in patina)));c=z.mix(z.ramp(sp,.53,.58,0,.8),c,tuple(min(1,q*1.7) for q in basis))
    h=z.r('ADD',z.noise(60,4,.6),z.r('MULTIPLY',p,.35));e={}
    if kraft: e=dict(Emission_Color=glut,Emission_Strength=z.r('MULTIPLY',z.r('MULTIPLY',z.attr('riss'),z.ramp(z.noise(6,3),.3,.7,.15,1.4)),kraft))
    return z.set(Base_Color=c,Metallic=z.ramp(p,.2,.7,1.,.0),Roughness=z.ramp(p,0,1,*rau),Normal=z.bump(h,.35,.005),**e)
def leucht(name,f,k): z=N(name);return z.set(Base_Color=(0,0,0),Emission_Color=f,Emission_Strength=k,Roughness=.4)
def geist(name,f,k,dicht=.35):
    z=N(name);lw=z.n('ShaderNodeLayerWeight',{'Blend':.35}).outputs['Facing'];e=z.n('ShaderNodeEmission',{'Color':(*f,1),'Strength':k}).outputs[0];t=z.n('ShaderNodeBsdfTransparent').outputs[0]
    a=z.r('MULTIPLY',z.ramp(z.noise(7,5),.40,.62,.06,1.),z.r('ADD',dicht,z.r('MULTIPLY',lw,.0)));mi=z.n('ShaderNodeMixShader',{0:a,1:t,2:e});z.t.links.new(mi.outputs[0],z.o.inputs['Surface']);return z.m
marmor=stein('marmor',(.20,.195,.18),(.40,.39,.36),haar=True);knochen=stein('knochen',(.26,.235,.19),(.50,.46,.37),.12);fels=stein('fels',(.13,.13,.125),(.31,.305,.285),kraft=3.);schiefer=stein('schiefer',(.035,.038,.045),(.095,.10,.11),1.,kraft=3.2)
bronze=metall('bronze',(.50,.27,.09),(.07,.20,.155));kohle=metall('kohle',(.20,.115,.045),(.018,.015,.013),.95,kraft=6.5,rau=(.35,.8));stahl=metall('stahl',(.42,.43,.44),(.13,.045,.016),.55)
z=N('zahn');zahn=z.set(Base_Color=z.mix(z.ramp(z.ao(.05),.9,.35),z.mix(z.ramp(z.noise(24,4),.35,.65),(.42,.36,.23),(.24,.18,.09)),(.03,.018,.01)),Roughness=.42,Normal=z.bump(z.noise(80,3),.2,.004))
z=N('gummi');gummi=z.set(Base_Color=z.mix(z.ramp(z.noise(18,4),.4,.7),(.012,.013,.014),(.05,.047,.042)),Roughness=.5,Normal=z.bump(z.noise(90,3),.4,.003))
z=N('tuch');ra=z.attr('rand');gew=z.n('ShaderNodeTexWave',{'Vector':z.p,'Scale':70.,'Distortion':2.,'Detail':2.}).outputs[1];c=z.mix(z.ramp(z.noise(6,6,.65),.3,.7),(.050,.014,.085),(.105,.034,.15));c=z.mix(z.ramp(z.ao(.09),.95,.35,0,.9),c,(.008,.004,.012));c=z.mix(z.r('MULTIPLY',ra,z.ramp(z.noise(14,4),.32,.5,.25,1.)),c,(.42,.24,.07));c=z.mix(z.r('MULTIPLY',z.ramp(z.noise(9,6,.7),.5,.7),.45),c,(.10,.085,.065))
tuch=z.set(Base_Color=c,Roughness=.86,Sheen_Weight=.35,Sheen_Tint=(.5,.4,.7),Normal=z.bump(z.r('ADD',gew,z.noise(140,3)),.35,.003))
# ---------- Körper ----------
k=netz('koerper',marmor);d=np.load('m/koerper.npz');V,Fc=d['v'],d['f'];ax=np.abs(V[:,0]);aa=np.abs(np.arctan2(V[:,0],V[:,2]+.02));sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
hl=2.80-.030*np.cos(aa*4)-.40*sm(.80,1.08,aa)-.22*sm(1.65,2.3,aa);hl=hl+.010*np.sin(aa*31)*.4
E=np.sqrt((V[:,0]/.425)**2+((V[:,1]-2.57)/.455)**2+((V[:,2]+.04)/.455)**2);ohr=(E>1.06)&(V[:,1]<2.62)&(ax>.36)
f=sm(2.43,2.86,V[:,1])*sm(-.004,.006,V[:,1]-hl)*(~ohr);f[E>1.12]=0
at=k.data.attributes.new('haar','FLOAT','POINT');at.data.foreach_set('value',(np.clip(f*1.15+.05*(f>0),0,.93)).astype(np.float32))
def straehnen(name,P,rad,mat):  # P: n x k x 3
    n,kk,_=P.shape;h=bpy.data.hair_curves.new(name);h.add_curves([kk]*n);h.attributes['position'].data.foreach_set('vector',M(P).ravel());r=h.attributes.get('radius') or h.attributes.new('radius','FLOAT','POINT');r.data.foreach_set('value',np.asarray(rad,np.float32).ravel());h.materials.append(mat);o=bpy.data.objects.new(name,h);s.collection.objects.link(o);return o
T=V[Fc];Nn=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);ar=np.linalg.norm(Nn,axis=1);Nn/=ar[:,None]+1e-12
if np.mean((Nn*(T.mean(1)-[0,2.5,0]))[T.mean(1)[:,1]>2.7].sum(1))<0:Nn=-Nn
fF=f[Fc].mean(1);w=ar*(.05*(fF>.01)+.95*fF);nh=95000;i=R.choice(len(Fc),nh,p=w/w.sum());u=np.sort(R.random((nh,2)),1);b=np.stack([u[:,0],u[:,1]-u[:,0],1-u[:,1]],1)[...,None];P0=(T[i]*b).sum(1);n0=Nn[i];ff=fF[i]
kamm=np.array([0,-.25,.55])+.25*R.normal(size=(nh,3));L=(.0028+.024*ff**1.2)*(.8+.4*R.random(nh));e1=P0+n0*L[:,None]*.6;e2=e1+(n0+kamm*.8)*L[:,None]*.45
z=N('haar');hb=z.t.nodes.new('ShaderNodeBsdfHairPrincipled');hb.parametrization='COLOR';hb.inputs['Color'].default_value=(.030,.062,.064,1);hb.inputs['Roughness'].default_value=.38;z.t.links.new(hb.outputs[0],z.o.inputs['Surface'])
straehnen('haare',np.stack([P0-n0*.002,e1,e2],1),np.tile([.0021,.0017,.0006],(nh,1)),z.m)
netz('arm_r',marmor);netz('arm_l',marmor);netz('schiene_r',bronze);netz('schiene_l',bronze);netz('brosche',bronze);netz('schein',kohle);netz('zahn',zahn);netz('sockel',schiefer)
d=np.load('m/tuch.npz');o=netz('tuch',tuch);v=d['v'];n=np.array([-.56,.83,-.05]);n/=np.linalg.norm(n);sb=np.abs((v-[-.07,1.66,0])@n);at=o.data.attributes.new('rand','FLOAT','POINT');at.data.foreach_set('value',(sm(.078,.084,sb)*sm(.112,.106,sb)).astype(np.float32))
# Augen
def kugel(c,r,mat,sub=5,name='k'):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=r,location=M(c));o=bpy.context.object;o.data.polygons.foreach_set('use_smooth',np.ones(len(o.data.polygons),bool))
    if mat:o.data.materials.append(mat)
    return o
for sx in(-1,1):
    c=np.array([sx*.172,2.478,.335]);z=N(f'auge{sx}');blick=np.array([-.16,.0,1.]);blick/=np.linalg.norm(blick);q=c+blick*.105
    di=z.n('ShaderNodeVectorMath',{0:z.p,1:tuple(M(q))},operation='DISTANCE').outputs['Value'];st=z.ramp(z.noise(45,4),.3,.7,.45,1.2)
    e=z.r('ADD',z.r('MULTIPLY',z.ramp(di,.026,.012),9.),z.r('MULTIPLY',z.r('MULTIPLY',z.ramp(di,.088,.030),st),2.3));z.set(Base_Color=(.01,.03,.03),Roughness=.15,Emission_Color=TK,Emission_Strength=z.r('ADD',e,.12));kugel(c,.100,z.m)
kugel((0,2.16,.10),.13,leucht('schlund',TK,.5),4)
# ---------- Geisterleib ----------
KP=np.array([[0,1.62,-.03],[0,1.42,-.05],[0,1.20,-.03],[.03,.98,.04],[.07,.78,.08],[.05,.58,.06],[-.05,.41,.01],[-.19,.27,-.02],[-.33,.17,.03],[-.42,.10,.13]]);tk=np.linspace(0,1,len(KP));K=CubicSpline(tk,KP);dK=K.derivative()
def rahmen(t):
    y=dK(t);y=-y/np.linalg.norm(y,axis=-1,keepdims=True);x=np.cross(y,np.array([0,0,1.]));x/=np.linalg.norm(x,axis=-1,keepdims=True);return x,y,np.cross(x,y)
RR=lambda t:(.40*np.clip(1-t,0,1)**.80+.012)*sm(-.12,.20,t)
wt=.235+.665*(1-(1-np.linspace(0,1,10))**1.28)
for i,t in enumerate(wt):
    g=.205*(1-.70*(t-.235)/.665);v,fc,a=sdfnetz(8,(-1.02*g,-.52*g,-1.12*g),(1.02*g,.52*g,.55*g),g/34,None,i,g);x,y,zz=(q for q in rahmen(t));dr=.16*np.sin(i*2.1);c,sn=np.cos(dr),np.sin(dr);v=np.stack([c*v[:,0]+sn*v[:,2],v[:,1],-sn*v[:,0]+c*v[:,2]],1);vor=np.array([-.10,0,.36])*(RR(t)/RR(np.array(.30)))*sm(.05,.33,t+.04);netz(f'w{i}',knochen,(K(t)+vor+v[:,:1]*x+v[:,1:2]*y+v[:,2:]*zz).astype(np.float32),fc,None)
kn=0
for i in range(46):
    t=.18+.70*(i/46)**.9+.02*R.normal();gross=R.random()**2.2;g=(.030+.105*gross)*(1.15-.75*t);ph=i*2.39996+t*5;rad=RR(t)*(1.02+.42*R.random())+g*.6+.03;x,y,zz=rahmen(t);c=K(t)+rad*(np.cos(ph)*x+np.sin(ph)*zz)
    if c[1]<.10+g or (c[1]>1.12 and g>.07):continue
    if g>.032 and c[2]-K(t)[2]>.05 and abs(c[0]-K(t)[0]+.08)<.17+g:continue
    v,fc,a=sdfnetz(9,(-1.15*g,)*3,(1.15*g,)*3,g/24,None,i+3,g);q=np.linalg.qr(R.normal(size=(3,3)))[0];q*=np.sign(np.linalg.det(q));v=v*np.array([1,.78,.9],np.float32)@q.T;netz(f'b{i}',fels,(v+c).astype(np.float32),fc,a);kn+=1
def straenge(n,k,rf,tw,wil,t0=(.0,.3),t1=(.6,1.)):
    a=t0[0]+(t0[1]-t0[0])*R.random((n,1));b=t1[0]+(t1[1]-t1[0])*R.random((n,1))**.7;t=a+(b-a)*np.linspace(0,1,k)[None];ph=6.283*R.random((n,1))+tw*(1+.15*R.normal(size=(n,1)))*t**1.15*6.283
    ra=RR(t)*(rf[0]+(rf[1]-rf[0])*np.sqrt(R.random((n,1))))
    for h in range(1,4): ph=ph+wil/h*np.sin(h*6.0*t+6.283*R.random((n,1)));ra=ra*(1+wil*.30/h*np.sin(h*7.*t+6.283*R.random((n,1))))
    x,y,zz=rahmen(t.ravel());P=K(t.ravel())+ra.ravel()[:,None]*(np.cos(ph).ravel()[:,None]*x+np.sin(ph).ravel()[:,None]*zz);P=(P-np.array([0,0,.07])*(1-t.ravel())[:,None]).reshape(n,k,3);weg=(P[:,:,2]-K(t.ravel())[:,2].reshape(n,k))>.08;q=np.where(weg,.22,1.)*np.sin(np.pi*np.linspace(0.02,1,k))[None]**.7;return P,q;0,np.sin(np.pi*np.linspace(0.02,1,k))[None]**.7
P,q=straenge(330,44,(.70,1.02),1.35,.24);straehnen('fein',P,q*(.0010+.0018*R.random((330,1))),geist('g1',(.006,.50,.38),.85,.38))
P,q=straenge(46,56,(.85,1.06),1.35,.18);straehnen('mittel',P,q*(.0035+.0045*R.random((46,1))),geist('g2',(.008,.62,.46),1.15,.42))
P,q=straenge(8,80,(.92,1.14),1.45,.12,(.02,.2),(.75,1.));straehnen('dick',P,q*(.010+.014*R.random((8,1))),geist('g3',(.012,.78,.58),1.7,.60))
P,q=straenge(90,50,(1.1,1.5),1.7,.4,(.1,.6),(.7,1.));straehnen('weit',P,q*(.0012+.002*R.random((90,1))),geist('g4',(.008,.62,.46),1.3,.45))
# weicher Nebel
t=np.linspace(.02,1,70);ph=np.linspace(0,6.2832,49)[:-1];x,y,zz=rahmen(t);r=RR(t)*1.05;vv=(K(t)[:,None]+r[:,None,None]*(np.cos(ph)[None,:,None]*x[:,None]+np.sin(ph)[None,:,None]*zz[:,None])).reshape(-1,3);i,j=np.meshgrid(np.arange(69),np.arange(48),indexing='ij');q=lambda a,b:a*48+b%48;fc=np.stack([q(i,j),q(i+1,j),q(i+1,j+1),q(i,j+1)],-1).reshape(-1,4)
vv=np.vstack([vv,K(t[0]),K(t[-1])]);T3=np.vstack([fc[:,[0,1,2]],fc[:,[0,2,3]],np.stack([np.full(48,len(vv)-2),np.arange(48),(np.arange(48)+1)%48],1),np.stack([np.full(48,len(vv)-1),69*48+(np.arange(48)+1)%48,69*48+np.arange(48)],1)])
z=N('nebel');mp=z.n('ShaderNodeMapping',{'Vector':z.p,'Scale':(1.,1.,.42)}).outputs[0];de=z.r('MULTIPLY',z.ramp(z.noise(6.5,5,.6,2.2,mp),.44,.72),1.1);vo=z.n('ShaderNodeVolumePrincipled',{'Color':(.25,.7,.65,1),'Density':de,'Emission Color':(.02,.75,.60,1),'Emission Strength':z.r('MULTIPLY',de,.20)});z.t.links.new(vo.outputs[0],z.o.inputs['Volume']);z.t.nodes.remove(z.b);nb=netz('nebel',z.m,vv.astype(np.float32),T3.astype(np.int32));
# Energie in den Brüchen der Arme
S_=np.array
for S,E_,W in((S_([.50,1.70,0]),S_([.97,1.40,.14]),S_([.80,1.67,.60])),(S_([-.50,1.70,0]),S_([-.97,1.38,.14]),S_([-.90,1.53,.60]))):
    c=CubicSpline([0,.52,1],np.stack([S,E_,W]));n,kk=140,40;t=np.linspace(0,1,kk);A=c(t)+0;ph=6.283*R.random((n,1))+9*t[None]*(1+.2*R.normal(size=(n,1)));ra=.062*np.sqrt(R.random((n,1)))*(1+.3*np.sin(9*t[None]+6.28*R.random((n,1))));dd=c(t,1);dd/=np.linalg.norm(dd,axis=1,keepdims=True);x=np.cross(dd,[0,1,0]);x/=np.linalg.norm(x,axis=1,keepdims=True);y=np.cross(dd,x)
    straehnen('sehne',A[None]+ra[...,None]*(np.cos(ph)[...,None]*x[None]+np.sin(ph)[...,None]*y[None]),np.full((n,kk),.0024),geist('g5',(.01,.72,.52),1.6,.55))
# ---------- Mikrofon ----------
G=np.load('m/griff.npy');mc,A=G[:3].astype(float),G[3:].astype(float);ux=np.cross(A,[0,0,1.]);ux/=np.linalg.norm(ux);uz=np.cross(ux,A)
def dreh(name,prof,mat,n=72,riffel=0,rn=24):
    pr=np.array(prof,float);ph=np.linspace(0,2*np.pi,n,endpoint=False);h=pr[:,0];r=pr[:,1][:,None]*np.ones((1,n));
    if riffel: r=r+riffel*np.sin(ph*rn)[None]*np.array([p[2] if len(p)>2 else 0 for p in prof])[:,None]
    v=(mc+h[:,None,None]*A+r[...,None]*(np.cos(ph)[None,:,None]*ux+np.sin(ph)[None,:,None]*uz)).reshape(-1,3);m=len(pr);i,j=np.meshgrid(np.arange(m-1),np.arange(n),indexing='ij');q=lambda a,b:a*n+b%n;f4=np.stack([q(i,j),q(i,j+1),q(i+1,j+1),q(i+1,j)],-1).reshape(-1,4);return netz(name,mat,v.astype(np.float32),f4.astype(np.int32))
def glatt(p,k=8):
    p=np.array(p,float);d=np.r_[0,np.cumsum(np.hypot(*np.diff(p[:,:2],axis=0).T))];q=np.linspace(0,d[-1],k*len(p));return np.stack([np.interp(q,d,p[:,c]) for c in range(p.shape[1])],1)
z=N('griff');griff=z.set(Base_Color=z.mix(z.ramp(z.spitz(),.52,.57),z.mix(z.ramp(z.noise(12,5),.5,.65),(.018,.019,.022),(.09,.035,.014)),(.30,.29,.27)),Metallic=.85,Roughness=z.ramp(z.noise(20,4),.3,.7,.3,.6),Normal=z.bump(z.noise(120,3),.25,.003))
dreh('handgriff',glatt([(-.36,.0,0),(-.36,.050,0),(-.35,.056,0),(-.30,.057,0),(-.29,.057,1),(-.20,.060,1),(0,.070,1),(.13,.080,1),(.14,.081,0),(.20,.092,0),(.215,.0,0)],14),griff,144,.0022,36)
for a,b,r in((-.375,-.335,.068),(.185,.235,.112),(.145,.160,.090)): dreh('ring',glatt([(a,.02),(a,r-.008),(a+.008,r),(b-.008,r),(b,r-.008),(b,.02)],6),bronze)
KC=mc+A*.40;KR=.185
def aufk(th,ph,r=KR): return KC+np.asarray(r)[...,None]*((np.sin(th)*np.cos(ph))[...,None]*ux+(np.sin(th)*np.sin(ph))[...,None]*uz+np.cos(th)[...,None]*A)
W=[]  # geflochtenes Gitter, schräg laufend, mit Dellen
del_=[(aufk(np.array(1.0),np.array(2.2),1.),.055),(aufk(np.array(.9),np.array(.2),1.),.03)]
for ri in(1,-1):
    for i in range(44):
        th=np.linspace(.10,2.55,110);ph=i/44*6.2832+ri*1.25*np.log(np.tan(th/2)+1e-3)*.62;w=.0030*np.sin(th*44+(i%2)*np.pi)*ri;W.append(aufk(th,ph,(KR+w)))
W=np.array(W)
for i,(c,tief) in enumerate(((aufk(np.array(1.05),np.array(1.9)),.045),(aufk(np.array(.7),np.array(4.6)),.03))): dd=np.linalg.norm(W-c,axis=-1);W-=((W-KC)/KR)*(tief*np.exp(-(dd/.06)**2))[...,None]
straehnen('gitter',W,np.full(W.shape[:2],.0036),stahl);o=kugel(KC,KR-.018,None,5);z=N('kern');o.data.materials.append(z.set(Base_Color=(.006,.010,.010),Roughness=.9,Emission_Color=TK,Emission_Strength=z.ramp(z.noise(9,4),.42,.75,.0,2.4)))
dreh('guertel',glatt([(.385,.16),(.385,.190),(.392,.198),(.418,.198),(.425,.190),(.425,.16)],6),bronze)
sx=mc+A*.06+uz*.078*0;  # Schalter
sr=np.cross(A,np.array([-.2,.1,1.]));sr/=np.linalg.norm(sr);sn=np.cross(sr,A);bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;from mathutils import Matrix
Q=np.stack([M(sr),M(A),M(sn)],1);o.matrix_world=Matrix.Translation(Vector(M(mc+A*.165*0+A*.0-A*.22+sn*.062)))@Matrix(Q.tolist()).to_4x4()@Matrix.Diagonal((.03,.055,.022,1));bv=o.modifiers.new('b','BEVEL');bv.width=.005;bv.segments=3;o.data.materials.append(bronze)
# Funkmikrofon: geschlossene Endkappe
dreh('kappe',glatt([(-.415,.0),(-.415,.026),(-.409,.040),(-.396,.051),(-.378,.057),(-.35,.057)],10),griff)
dreh('kappenring',glatt([(-.408,.030),(-.413,.036),(-.409,.043),(-.400,.043)],6),bronze)
# ---------- Staub, Funken ----------
def punkte(P,r,mat):
    b=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],float);ff=np.array([[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]]);v=(P[:,None]+b[None]*np.asarray(r)[:,None,None]).reshape(-1,3);netz('staub',mat,v.astype(np.float32),(ff[None]+6*np.arange(len(P))[:,None,None]).reshape(-1,3).astype(np.int32),None,False)
n=420;t=R.random(n)**.8;x,y,zz=rahmen(t);ph=6.283*R.random(n);ra=RR(t)+.05+.45*R.random(n)**2.2;punkte(K(t)+ra[:,None]*(np.cos(ph)[:,None]*x+np.sin(ph)[:,None]*zz)+.03*R.normal(size=(n,3)),.0022+.006*R.random(n)**3,leucht('fk',TK,6.))
n=260;t=R.random(n);x,y,zz=rahmen(t);ph=6.283*R.random(n);ra=RR(t)+.04+.30*R.random(n);punkte(K(t)+ra[:,None]*(np.cos(ph)[:,None]*x+np.sin(ph)[:,None]*zz),.003+.010*R.random(n)**2,fels)
n=90;a=6.283*R.random(n);ra=.43+.05*R.normal(size=n);punkte(np.stack([ra*np.cos(a),3.42+.30*R.random(n)**1.6,ra*np.sin(a)-.07],1)+.02*R.normal(size=(n,3)),.0016+.004*R.random(n)**2,leucht('gl',GLUT,14.))
# ---------- Umgebung ----------
z=N('wand');dunst(z,6.5,17.);wand=z.set(Base_Color=(.03,.034,.04),Roughness=.95,Normal=z.bump(z.noise(3,6),.5,.05))
def saeule(i,x,zp,dr,kip=0):
    d=np.load(f'm/saeule{i}.npz');o=netz(f's{i}{x}',saeulen,d['v'],d['f']);o.location=M((x,-.40,zp));o.rotation_euler=(0,kip,dr);o.scale=(1.25,)*3
saeulen=stein('saeulen',(.07,.072,.078),(.16,.16,.165),1.,fern=True)
saeule(0,2.75,-3.6,.4);saeule(1,-2.35,-2.9,2.);saeule(2,-3.9,-5.2,1.);saeule(1,4.6,-6.2,3.)
bpy.ops.mesh.primitive_plane_add(size=40,location=(0,0,-.41));bpy.context.object.data.materials.append(wand)
for i in range(26):
    g=.06+.20*R.random()**2;a=R.uniform(0,6.283);r=R.uniform(1.7,3.6);p=np.array([r*np.cos(a),-.40+g*.45,r*np.sin(a)-.6])
    if p[2]>1.9:continue
    v,fc,_=sdfnetz(9,(-1.15*g,)*3,(1.15*g,)*3,g/16,None,200+i,g);netz(f'tr{i}',saeulen,(v*np.array([1,.7,.9],np.float32)+p).astype(np.float32),fc,None)
w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;nt=w.node_tree;bg=nt.nodes['Background'];tc=nt.nodes.new('ShaderNodeTexCoord');gr=nt.nodes.new('ShaderNodeSeparateXYZ');mr=nt.nodes.new('ShaderNodeValToRGB');nt.links.new(tc.outputs['Generated'],gr.inputs[0]);nt.links.new(gr.outputs[2],mr.inputs[0]);mr.color_ramp.elements[0].color=(*DUNST,1);mr.color_ramp.elements[1].color=(.0022,.0035,.0075,1);mr.color_ramp.elements[0].position=.5;mr.color_ramp.elements[1].position=.68;nt.links.new(mr.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=1.
licht(s,(-3.4,5.0,4.2),(0,2.0,.1),1.3,330,(1.,.93,.84));licht(s,(3.6,3.8,-3.4),(0,2.0,0),1.6,420,(.22,.92,.82));licht(s,(-3.8,2.6,-3.0),(0,1.9,0),1.4,190,(.42,.34,1.));licht(s,(3.5,2.2,5.),(0,1.7,0),3.5,38,(.55,.75,.9));licht(s,(-2.4,1.5,4.6),(0,.6,.2),.9,60,(1.,.88,.74));licht(s,(2.4,3.5,-1.4),(2.9,1.6,-3.6),1.2,55,(.2,.8,.75));licht(s,(-3.6,3.6,-1.),(-2.5,.8,-2.9),1.2,45,(.35,.5,.8))
s.view_settings.view_transform='AgX'
for l in('AgX - Medium High Contrast','Medium High Contrast'):
    try:s.view_settings.look=l;break
    except Exception:pass
s.view_settings.exposure=.35
s.cycles.use_denoising=True;s.cycles.max_bounces=6;s.cycles.transparent_max_bounces=48;s.cycles.volume_bounces=0;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.02;s.cycles.sample_clamp_indirect=6
print('Brocken',kn,'Dreiecke',sum(len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'),flush=True)
SI={'held':((-2.05,2.30,7.7),(.0,1.60,0),64,(.8,1.),2.2),'gesicht':((-1.05,2.52,3.6),(.02,2.42,.1),88,(1,1),2.8),'leib':((-1.2,1.25,4.2),(0,.80,0),78,(1,1),2.8),'seite':((-6.6,2.3,3.2),(0,1.60,0),64,(.8,1),None),'hinten':((3.2,2.5,-7.2),(0,1.60,0),64,(.8,1),None),'ohr':((-3.3,2.62,1.3),(-.30,2.44,0),110,(1,1),4.),'hand':((-1.7,2.0,4.0),(-.72,1.62,.5),120,(1,1),None),'mikro':((.0,2.0,4.4),(.62,1.75,.6),105,(1,1),None)}
def bild(n,px,sam,ziel):
    p,q,b,(fx,fy),bl=SI[n];kamera(s,p,q,b,bl);s.render.resolution_x,s.render.resolution_y=int(px*fx),int(px*fy);s.cycles.samples=sam;s.render.filepath=ziel;bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    px,sam=int(sys.argv[2]),int(sys.argv[3])
    import time
    for n in sys.argv[1].split(','): t0=time.time();bild(n,px,sam,f'{HIER}/r_{n}.png');print(n,round(time.time()-t0),'s',flush=True)
