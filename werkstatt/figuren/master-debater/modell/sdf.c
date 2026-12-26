/* Master Debater als Formeln (Abstandsfunktionen): Kopf, Körper, Arme, Tuch,
   Schienen, Heiligenschein, Wirbel, Brocken, Sockel, Säulen. y zeigt nach oben. */
#include <math.h>
#include <stdint.h>
#include <stddef.h>
typedef struct{float x,y,z;}V;
#define F static inline float
#define G static inline V
G v(float x,float y,float z){V r={x,y,z};return r;}
G add(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);} G sub(V a,V b){return v(a.x-b.x,a.y-b.y,a.z-b.z);} G mul(V a,float s){return v(a.x*s,a.y*s,a.z*s);}
F dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} F len(V a){return sqrtf(dot(a,a));} G nrm(V a){return mul(a,1/len(a));}
G cross(V a,V b){return v(a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x);} G mix(V a,V b,float t){return add(mul(a,1-t),mul(b,t));}
F cl(float x,float a,float b){return x<a?a:x>b?b:x;} F mx(float a,float b){return a>b?a:b;} F mn(float a,float b){return a<b?a:b;}
F ss(float a,float b,float x){x=cl((x-a)/(b-a),0,1);return x*x*(3-2*x);}
F smin(float a,float b,float k){float h=mx(k-fabsf(a-b),0)/k;return mn(a,b)-h*h*k*.25f;} F smax(float a,float b,float k){return -smin(-a,-b,k);}
F el(V p,V c,V r){p=sub(p,c);float a=p.x/r.x,b=p.y/r.y,e=p.z/r.z;float k0=sqrtf(a*a+b*b+e*e);a/=r.x;b/=r.y;e/=r.z;float k1=sqrtf(a*a+b*b+e*e);return k1<1e-5f?-r.x:k0*(k0-1)/k1;}
F cap(V p,V a,V b,float r1,float r2){V pa=sub(p,a),ba=sub(b,a);float h=cl(dot(pa,ba)/dot(ba,ba),0,1);return len(sub(pa,mul(ba,h)))-(r1+(r2-r1)*h);}
F box(V p,V b,float r){V q=v(fabsf(p.x)-b.x+r,fabsf(p.y)-b.y+r,fabsf(p.z)-b.z+r);V m=v(mx(q.x,0),mx(q.y,0),mx(q.z,0));return len(m)+mn(mx(q.x,mx(q.y,q.z)),0)-r;}
F h1(int x,int y,int z,int s){uint32_t h=(uint32_t)x*374761393u+(uint32_t)y*668265263u+(uint32_t)z*2147483647u*3u+(uint32_t)s*1274126177u;h=(h^(h>>13))*1274126177u;h^=h>>16;h*=2246822519u;h^=h>>13;return (h&0xffffff)/16777216.f;}
F noi(V p){int i=floorf(p.x),j=floorf(p.y),k=floorf(p.z);float x=p.x-i,y=p.y-j,z=p.z-k;x=x*x*x*(x*(x*6-15)+10);y=y*y*y*(y*(y*6-15)+10);z=z*z*z*(z*(z*6-15)+10);
 #define H(a,b,c) h1(i+a,j+b,k+c,0)
 float a=H(0,0,0)*(1-x)+H(1,0,0)*x,b=H(0,1,0)*(1-x)+H(1,1,0)*x,c=H(0,0,1)*(1-x)+H(1,0,1)*x,d=H(0,1,1)*(1-x)+H(1,1,1)*x;return (a*(1-y)+b*y)*(1-z)+(c*(1-y)+d*y)*z;}
F fbm(V p,int o){float s=0,a=.5f,n=0;for(int i=0;i<o;i++){s+=a*noi(p);n+=a;a*=.5f;p=v(p.x*2.03f+3.1f,p.y*2.03f+7.7f,p.z*2.03f+1.3f);}return s/n;}
static void wor(V p,float*f1,float*edge){int i=floorf(p.x),j=floorf(p.y),k=floorf(p.z);float a=9;V A={0,0,0};for(int x=-1;x<2;x++)for(int y=-1;y<2;y++)for(int z=-1;z<2;z++){V o=v(i+x+h1(i+x,j+y,k+z,1),j+y+h1(i+x,j+y,k+z,2),k+z+h1(i+x,j+y,k+z,3));V r=sub(o,p);float d=dot(r,r);if(d<a){a=d;A=r;}}*f1=sqrtf(a);if(!edge)return;float e=9;for(int x=-2;x<3;x++)for(int y=-2;y<3;y++)for(int z=-2;z<3;z++){V o=v(i+x+h1(i+x,j+y,k+z,1),j+y+h1(i+x,j+y,k+z,2),k+z+h1(i+x,j+y,k+z,3));V r=sub(o,p);V q=sub(r,A);float l=dot(q,q);if(l>1e-6f)e=mn(e,dot(mul(add(A,r),.5f),mul(q,1/sqrtf(l))));}*edge=e;}
F flint(V p,float s){float a,b;wor(mul(p,s),&a,0);wor(add(mul(p,s*2.3f),v(4,9,2)),&b,0);return .72f*a+.28f*b;}
/* Risse: Abstand zur Bruchlinie in Metern, mit verzogenem Raum */
F riss(V p){V q=add(p,mul(v(noi(mul(p,9))-.5f,noi(add(mul(p,9),v(5,1,8)))-.5f,noi(add(mul(p,9),v(2,7,3)))-.5f),.09f));float a,e;wor(add(mul(q,3.4f),v(4.1f,2.6f,7.3f)),&a,&e);float w=noi(add(mul(p,2.6f),v(3,3,1)));return e/3.4f+.05f*ss(.52f,.36f,w);}
F rmask(V p){return ss(1.80f,1.70f,p.y-.10f*ss(.42f,.6f,fabsf(p.x)));}
/* ---------- Haltung ---------- */
typedef struct{V c,X,Y,Z;float s;V j[5][4];float r[5][4];}Hand;static Hand HO,HG;
static V S1={.56f,1.68f,0},E1={.97f,1.40f,.14f},W1={.80f,1.67f,.60f},S0={-.56f,1.68f,0},E0={-.97f,1.38f,.14f},W0={-.90f,1.53f,.60f},AX;
static void hinit(Hand*h,int g){static const float bx[4]={.108f,.038f,-.033f,-.100f},ls[4]={1,1.09f,1.02f,.82f};
 for(int i=0;i<4;i++){float a[3];const float D=.0174533f;if(g){a[0]=40;a[1]=105;a[2]=160;}else{a[0]=4+5*i;a[1]=16+8*i;a[2]=30+9*i;}float L[3]={g?.1f:.105f*ls[i],g?.1f:.082f*ls[i],g?.068f:.062f*ls[i]};float sp=g?0:(1.4f-i)*.13f;V p=v(bx[i],.10f-.012f*fabsf(i-1.2f),0);h->j[i][0]=p;for(int k=0;k<3;k++){float c=cosf(a[k]*D),s=sinf(a[k]*D);p=add(p,mul(v(sp*c,c*sqrtf(1-sp*sp),s),L[k]));h->j[i][k+1]=p;}float q=i==3?.86f:1;float R[4]={.043f,.039f,.035f,.030f};for(int k=0;k<4;k++)h->r[i][k]=R[k]*q;}
 static const V tg[4]={{.10f,-.06f,.02f},{.135f,-.045f,.115f},{.125f,.02f,.19f},{.115f,.082f,.205f}},to[4]={{.09f,-.06f,.02f},{.175f,-.005f,.05f},{.235f,.065f,.068f},{.268f,.128f,.075f}};static const float tr[4]={.052f,.045f,.040f,.034f};for(int k=0;k<4;k++){h->j[4][k]=g?tg[k]:to[k];h->r[4][k]=tr[k];}h->s=1.2f;}
void init(float*out){V Y=nrm(v(-.10f,.90f,.42f)),Z=v(.12f,-.38f,.92f);Z=nrm(sub(Z,mul(Y,dot(Y,Z))));HO.Y=Y;HO.Z=Z;HO.X=cross(Y,Z);HO.c=add(W0,mul(Y,.17f));HO.c.z+=.03f;hinit(&HO,0);
 AX=nrm(v(-.52f,.80f,-.20f));V f=nrm(sub(W1,E1));f=nrm(sub(f,mul(AX,dot(f,AX))));HG.X=AX;HG.Y=f;HG.Z=mul(cross(AX,f),-1);HG.c=add(W1,mul(nrm(add(f,mul(nrm(sub(W1,E1)),.6f))),.16f));hinit(&HG,1);
 V m=add(HG.c,add(mul(HG.Y,.07f*1.2f),mul(HG.Z,.107f*1.2f)));out[0]=m.x;out[1]=m.y;out[2]=m.z;out[3]=AX.x;out[4]=AX.y;out[5]=AX.z;}
F hand(V p,const Hand*h){V q=sub(p,h->c);q=mul(v(dot(q,h->X),dot(q,h->Y),dot(q,h->Z)),1/h->s);float b=len(q)-.5f;if(b>.1f)return b*h->s;
 float d=box(sub(q,v(.003f,0,-.002f)),v(.142f-.02f*ss(.05f,-.12f,q.y),.118f,.05f),.045f);d=smin(d,el(q,v(.088f,-.035f,.035f),v(.055f,.085f,.045f)),.03f);d=smin(d,el(q,v(-.095f,-.03f,.028f),v(.04f,.085f,.04f)),.03f);d=smax(d,-el(q,v(0,.0f,.085f),v(.06f,.075f,.045f)),.04f);
 d=smin(d,cap(q,v(0,-.2f,0),v(0,-.07f,0),.074f,.082f),.05f);
 for(int i=0;i<5;i++){float f=1e9;for(int k=0;k<3;k++){f=smin(f,cap(q,h->j[i][k],h->j[i][k+1],h->r[i][k]*.94f,h->r[i][k+1]*.95f),.008f);}for(int k=0;k<3;k++)f=smin(f,len(sub(q,h->j[i][k]))-h->r[i][k]*1.07f,.016f);
  /* Falten an den Gelenken, Nagel */
  for(int k=1;k<3;k++){V t=nrm(sub(h->j[i][k+1],h->j[i][k-1]));float s=fabsf(dot(sub(q,h->j[i][k]),t));f+=.0035f*ss(.007f,.0f,s);}
  {V t=nrm(sub(h->j[i][3],h->j[i][2]));V e=h->j[i][3];V bk=nrm(sub(sub(h->j[i][2],h->j[i][1]),mul(t,dot(sub(h->j[i][2],h->j[i][1]),t))));if(i==4)bk=v(.3f,-.3f,-.9f);V nz=nrm(add(v(0,0,-1),mul(t,t.z)));V n=i==4?nrm(sub(bk,mul(t,dot(bk,t)))):nz;V w=cross(t,n);V r=sub(q,add(e,add(mul(t,.004f),mul(n,.0245f))));V l=v(dot(r,w),dot(r,t),dot(r,n));f=smin(f,el(l,v(0,0,0),v(.017f,.024f,.005f)),.004f);f=smax(f,-(fabsf(el(l,v(0,0,0),v(.022f,.029f,.012f)))-.0022f),.003f);}
  d=smin(d,f,i==4?.035f:.018f);}
 return d*h->s;}
/* ---------- Kopf ---------- */
F ear(V s){/* s: gespiegelt, x nach außen */ V q=sub(s,v(.400f,2.425f,-.02f));float c=cosf(.36f),n=sinf(.36f);V e=v(c*q.x+n*q.z,q.y,-n*q.x+c*q.z);/* e.x nach außen, e.z nach vorn */ e=mul(e,1/1.0f);float t=.10f;e=v(e.x,e.y*cosf(t)-e.z*sinf(t),e.y*sinf(t)+e.z*cosf(t));if(len(e)>.35f)return len(e)-.25f;
 static const float H[14][3]={{.004f,-.012f,.016f},{.034f,.012f,.026f},{.060f,.048f,.034f},{.058f,.094f,.040f},{.028f,.128f,.046f},{-.016f,.134f,.050f},{-.056f,.112f,.052f},{-.080f,.068f,.054f},{-.084f,.018f,.052f},{-.074f,-.030f,.046f},{-.055f,-.072f,.038f},{-.030f,-.104f,.030f},{-.002f,-.118f,.024f},{.022f,-.100f,.018f}};
 float he=1e9;for(int i=0;i<13;i++){float r=i<2?.0095f+.003f*i:i>9?.0165f-.0012f*(i-9):.0165f;he=smin(he,cap(e,v(H[i][2],H[i][1],H[i][0]),v(H[i+1][2],H[i+1][1],H[i+1][0]),r,r),.006f);}
 static const float A[6][3]={{.022f,.088f,.030f},{-.014f,.070f,.040f},{-.042f,.036f,.046f},{-.047f,-.008f,.044f},{-.034f,-.046f,.036f},{-.006f,-.066f,.028f}};float an=1e9;for(int i=0;i<5;i++)an=smin(an,cap(e,v(A[i][2],A[i][1],A[i][0]),v(A[i+1][2],A[i+1][1],A[i+1][0]),.012f,.012f),.01f);
 {float a2=cap(e,v(.040f,.070f,-.014f),v(.030f,.050f,.034f),.010f,.008f);an=smin(an,a2,.012f);}
 V b=v(e.x-.018f-.16f*fmaxf(-e.z,0)-.02f*0,e.y-.006f,e.z+.012f);float pl=el(b,v(0,0,0),v(.017f,.122f,.074f));
 float con=el(e,v(.030f,-.014f,-.004f),v(.034f,.046f,.034f));pl=smax(pl,-con,.010f);
 float d=smin(pl,he,.012f);d=smin(d,an,.010f);d=smin(d,el(e,v(.030f,-.016f,.044f),v(.013f,.020f,.012f)),.012f);d=smin(d,len(sub(e,v(.032f,-.062f,.012f)))-.012f,.012f);d=smin(d,el(e,v(.028f,-.106f,.004f),v(.015f,.030f,.030f)),.014f);
 float root=el(e,v(-.02f,-.005f,.012f),v(.06f,.095f,.042f));root=smax(root,-con,.01f);d=smin(d,root,.02f);d=smax(d,-el(e,v(.020f,-.018f,.012f),v(.03f,.016f,.013f)),.008f);return d;}
F head(V p){float ax=fabsf(p.x);V s=v(ax,p.y,p.z);
 float h=el(p,v(0,2.57f,-.04f),v(.425f,.455f,.455f));h=smin(h,el(p,v(0,2.40f,.10f),v(.345f,.33f,.335f)),.12f);h=smin(h,el(p,v(0,2.20f,.13f),v(.275f,.18f,.275f)),.10f);h=smin(h,el(s,v(.265f,2.22f,.06f),v(.085f,.10f,.14f)),.07f);h=smin(h,el(p,v(0,2.055f,.335f),v(.125f,.085f,.085f)),.07f);h=smax(h,-cap(p,v(0,2.01f,.44f),v(0,2.075f,.435f),.006f,.006f),.035f);
 h=smin(h,cap(s,v(.19f,2.355f,.375f),v(.355f,2.42f,.17f),.058f,.05f),.07f);h=smax(h,-el(s,v(.315f,2.225f,.32f),v(.085f,.13f,.12f)),.10f);h=smax(h,-el(s,v(.44f,2.60f,.16f),v(.06f,.12f,.12f)),.10f);
 /* Augenhöhlen, Brauen */
 h=smax(h,-el(s,v(.172f,2.482f,.475f),v(.138f,.088f,.125f)),.045f);
 {float a=cap(s,v(.040f,2.566f,.440f),v(.205f,2.640f,.408f),.046f,.040f),b=cap(s,v(.205f,2.640f,.408f),v(.365f,2.600f,.255f),.040f,.018f);float br=smin(a,b,.04f);float u=ax;br=smax(br,(p.z-.40f)*.35f+(2.585f+.42f*(u-.05f)-.10f*ss(.18f,.36f,u)-.045f)-p.y,.02f);h=smin(h,br,.075f);
  float hb=cap(s,v(.075f,2.592f,.470f),v(.215f,2.662f,.425f),.022f,.022f);hb=mn(hb,cap(s,v(.215f,2.662f,.425f),v(.35f,2.618f,.285f),.022f,.010f));if(hb<.02f)h-=ss(.012f,-.012f,hb)*(.007f+.0065f*sinf((s.x*1.0f-s.y*1.25f)*230+5*noi(mul(p,20))));}
 h=smax(h,-cap(s,v(.022f,2.545f,.505f),v(.034f,2.635f,.490f),.004f,.003f),.022f);
 for(int i=0;i<2;i++){float y=2.735f+.045f*i+.022f*cosf(ax*13)-.012f;h+=.006f*ss(.016f,.0f,fabsf(p.y-y))*ss(.26f,.17f,ax)*ss(.2f,.3f,p.z);}
 /* Lider */
 {float r=len(sub(s,v(.172f,2.478f,.335f)));float up=smax(fabsf(r-.119f)-.013f,(2.508f+.46f*(ax-.172f))-p.y,.010f),lo=smax(fabsf(r-.117f)-.011f,p.y-(2.428f+.12f*(ax-.172f)),.010f);float cu=.30f-p.z;h=smin(h,smax(mn(up,lo),cu,.01f),.018f);}
 h=smin(h,cap(s,v(.10f,2.395f,.445f),v(.22f,2.385f,.41f),.012f,.010f),.03f);
 /* Nase */
 {float y=cl((2.61f-p.y)/.285f,0,1);float zr=.432f+.172f*powf(y,1.12f)+.012f*ss(.35f,.0f,fabsf(y-.42f));float w=.026f+.028f*y*y;float n=smax((ax-w-(zr-p.z)*.30f)*.93f,p.z-zr,.028f);n=smax(n,2.332f-.10f*(p.z-.5f)-p.y,.018f);n=mx(n,p.y-2.66f);n=mx(n,.3f-p.z);n=smin(n,el(p,v(0,2.352f,.575f),v(.038f,.030f,.034f)),.022f);
  float wg=el(s,v(.066f,2.360f,.485f),v(.034f,.034f,.052f));n=smin(n,wg,.016f);n=smax(n,-el(s,v(.036f,2.322f,.520f),v(.020f,.024f,.034f)),.008f);
  V c=sub(p,v(.03f,2.355f,.615f));float cut=dot(c,nrm(v(.42f,-.25f,.85f)))+.016f+.022f*(flint(p,22)-.45f);n=smax(n,cut,.003f);h=smin(h,n,.020f);h=smax(h,-cap(s,v(.112f,2.372f,.468f),v(.092f,2.335f,.47f),.004f,.004f),.016f);}
 h=smax(h,-cap(s,v(.112f,2.335f,.462f),v(.205f,2.180f,.405f),.006f,.004f),.045f);
 /* Mund */
 {static const V U[4]={{0,2.221f,.462f},{.030f,2.230f,.461f},{.090f,2.214f,.438f},{.145f,2.166f,.388f}},L[4]={{.145f,2.160f,.388f},{.105f,2.103f,.412f},{.050f,2.086f,.430f},{0,2.084f,.434f}};float l=1e9;for(int i=0;i<3;i++){l=smin(l,cap(s,U[i],U[i+1],.0135f-.002f*i,.0115f-.002f*i),.01f);l=smin(l,cap(s,L[i],L[i+1],.0095f+.003f*i,.0125f+.002f*i),.01f);}h=smin(h,l,.028f);h=smax(h,-el(p,v(0,2.158f,.46f),v(.126f,.060f,.20f)),.014f);h=smax(h,-cap(p,v(0,2.30f,.495f),v(0,2.262f,.505f),.006f,.008f),.018f);}
 h=smin(h,ear(s),.018f);
 return h;}
F torso(V p,int voll){float ax=fabsf(p.x);V s=v(ax,p.y,p.z);
 float b=el(p,v(0,1.56f,-.02f),v(.455f,.43f,.32f));b=smin(b,el(s,v(.33f,1.52f,-.06f),v(.17f,.27f,.21f)),.08f);b=smin(b,el(s,v(.205f,1.635f,.195f),v(.215f,.145f,.125f)),.045f);b=smax(b,-cap(p,v(0,1.80f,.335f),v(0,1.30f,.345f),.008f,.012f),.055f);
 for(int i=0;i<1;i++)b=smin(b,el(s,v(.098f,1.425f-.135f*i,.255f-.01f*i),v(.092f,.062f,.055f)),.030f);
 for(int i=0;i<3;i++)b=smin(b,cap(s,v(.27f+.02f*i,1.44f-.075f*i,.20f),v(.42f,1.50f-.07f*i,.02f),.022f,.02f),.035f);
 b=smin(b,cap(s,v(.045f,1.815f,.235f),v(.22f,1.835f,.215f),.028f,.024f),.035f);b=smin(b,cap(s,v(.22f,1.835f,.215f),v(.47f,1.845f,.05f),.024f,.028f),.035f);
 b=smin(b,cap(s,v(.09f,2.05f,-.10f),v(.44f,1.83f,-.06f),.13f,.085f),.09f);
 float n=cap(p,v(0,1.80f,-.02f),v(0,2.18f,-.02f),.178f,.160f);n=smin(n,cap(s,v(.215f,2.22f,-.02f),v(.040f,1.850f,.205f),.040f,.026f),.055f);n=smin(n,el(p,v(0,1.985f,.135f),v(.040f,.05f,.04f)),.035f);n=smax(n,-el(p,v(0,1.862f,.245f),v(.03f,.03f,.04f)),.04f);b=smin(b,n,.055f);
 b=smin(b,el(s,v(.545f,1.70f,-.005f),v(.165f,.185f,.175f)),.055f);b=smax(b,-cap(s,v(.40f,1.80f,.17f),v(.43f,1.56f,.19f),.008f,.008f),.04f);
 return b;}
F verwittern(V p,float d,float st){if(fabsf(d)>.05f)return d;float a=fbm(mul(p,4.2f),3);d+=st*(.030f*ss(.56f,.74f,a)*(.45f+flint(p,11)*.9f)+.006f*(fbm(mul(p,17),3)-.5f)+.0030f*(noi(mul(p,85))-.5f));return d;}
F kerben(V p,float d){if(fabsf(d)>.04f)return d;float m=rmask(p);if(m<=0)return d;float k=riss(p);return d+m*(.020f*ss(.011f,.0f,k)+.006f*ss(.03f,.0f,k));}
F koerper(V p){float hb=len(sub(p,v(0,2.48f,.03f)))-.68f;float d=1e9;float t=torso(p,1);d=t;if(hb<.12f)d=smin(d,head(p),.045f);
 if(p.y<1.62f){float ax=fabsf(p.x);float cut=1.265f+.20f*expf(-(p.x-.02f)*(p.x-.02f)/.022f)*ss(-.05f,.2f,p.z)+.10f*ss(.3f,.5f,ax);d=smax(d,cut-p.y+.17f*(flint(p,6.5f)-.42f),.004f);d=smax(d,-el(p,v(0,1.38f,-.01f),v(.33f,.25f,.215f)),.02f);}
 /* Schulterbruch zu den Armen */
 {V s=v(fabsf(p.x),p.y,p.z);float c=dot(sub(s,v(.655f,1.60f,.03f)),nrm(v(.80f,-.56f,.2f)))+.10f*(flint(p,9)-.45f);d=smax(d,c,.004f);}
 float face=ss(.33f,.18f,len(sub(p,v(0,2.38f,.45f))));float ohr=ss(.20f,.12f,len(sub(v(fabsf(p.x),p.y,p.z),v(.47f,2.42f,-.05f))));float ko=ss(1.98f,2.10f,p.y);d=verwittern(p,d,mn(1-.80f*face-.72f*mn(ohr,1-face),1-.55f*ko-.35f*ss(2.62f,2.75f,p.y)));
 /* Ohr auf einer Seite angeschlagen */
 {float c=len(sub(p,v(-.505f,2.585f,-.125f)))-.062f+.05f*(flint(p,20)-.45f);d=smax(d,-c,.003f);}
 return kerben(p,d);}
F arm(V p,int r){V S=r?S1:S0,E=r?E1:E0,W=r?W1:W0;V u=nrm(sub(E,S)),f=nrm(sub(W,E));float Lu=len(sub(E,S)),Lf=len(sub(W,E));
 float d=cap(p,S,E,.135f,.098f);V m=add(S,mul(u,Lu*.52f));V up=nrm(sub(v(0,0,1),mul(u,u.z)));d=smin(d,cap(p,add(add(S,mul(u,Lu*.25f)),mul(up,.05f)),add(add(S,mul(u,Lu*.8f)),mul(up,.035f)),.085f,.06f),.05f);d=smin(d,cap(p,add(add(S,mul(u,Lu*.2f)),mul(up,-.06f)),add(add(S,mul(u,Lu*.75f)),mul(up,-.03f)),.08f,.06f),.05f);
 float g=cap(p,E,W,.102f,.076f);g=smin(g,cap(p,add(E,mul(f,.06f)),add(E,mul(f,Lf*.55f)),.115f,.088f),.05f);d=smin(d,g,.05f);d=smin(d,len(sub(p,sub(E,mul(add(mul(f,1),mul(u,-1)),.035f))))-.062f,.05f);
 d=smin(d,hand(p,r?&HG:&HO),.045f);
 float su=dot(sub(p,S),u),q=.10f*(flint(p,8.5f)-.45f);d=smax(d,(.165f)-su-q,.004f);
 float sf=dot(sub(p,E),f);float gap=.030f-fabsf(sf-.075f+.085f*(flint(add(p,v(3,0,0)),9)-.45f));float near=cap(p,E,W,.2f,.2f);if(near<0)d=smax(d,gap,.004f);
 float hd=len(sub(p,r?HG.c:HO.c));d=verwittern(p,d,.35f+.65f*ss(.2f,.35f,hd));float k0=d,k1=kerben(p,d);return k0+(k1-k0)*(.30f+.70f*ss(.16f,.30f,hd));}
/* ---------- Bronze ---------- */
static const char*MK[7]={"#######.","#.....#.","#.###.#.","#.#...#.","#.#####.","#.......","########"};
F mb(int i,int j){return (j<0||j>6)?0:MK[j][((i%8)+8)%8]=='#';}
F maeander(float u,float w){float x=u*8-.5f,y=w*7-.5f;int i=floorf(x),j=floorf(y);x=ss(.25f,.75f,x-i);y=ss(.25f,.75f,y-j);return (mb(i,j)*(1-x)+mb(i+1,j)*x)*(1-y)+(mb(i,j+1)*(1-x)+mb(i+1,j+1)*x)*y;}
F beule(V p){return .010f*(noi(mul(p,9))-.5f)+.002f*(noi(mul(p,60))-.5f);}
F schiene(V p,int r){V E=r?E1:E0,W=r?W1:W0;V f=nrm(sub(W,E));float L=len(sub(W,E));V q=sub(p,E);float s=dot(q,f);V a=nrm(sub(v(0,1,0),mul(f,f.y))),b=cross(f,a);float x=dot(q,a),y=dot(q,b);float R=sqrtf(x*x+y*y);float c0=L*.40f,c1=L*.93f,m=(c0+c1)/2,h=(c1-c0)/2;float t=(s-c0)/(c1-c0);float rr=.128f-.026f*t;float d=smax(fabsf(R-rr)-.013f,fabsf(s-m)-h,.008f);
 float w=(t-.2f)/.6f;if(w>0&&w<1)d-=.0065f*maeander(atan2f(y,x)*7/6.2831853f+20,w);
 for(int i=0;i<2;i++){float z=s-(i?c1:c0),e=R-rr-.006f;d=smin(d,sqrtf(z*z+e*e)-.0165f,.006f);}
 for(int i=0;i<6;i++){float an=i*1.0472f;V k=v(cosf(an)*(rr+.02f),sinf(an)*(rr+.02f),c0+.1f*(c1-c0));d=smin(d,len(v(x-k.x,y-k.y,s-k.z))-.0f-.010f,.004f);}
 d+=beule(p)*.6f;float ch=flint(p,10);d=smax(d,.030f*ss(.62f,.72f,noi(mul(p,7)))-.012f-fabsf(d)*.0f+.0f*ch-.02f,.004f);return d;}
/* ---------- Tuch ---------- */
F tuch(V p){V N=nrm(v(-.56f,.83f,-.05f));float s=dot(sub(p,v(-.07f,1.66f,0)),N);float a=atan2f(p.z,p.x*.9f+p.y*.45f-.75f);float w=.125f+.018f*sinf(a*2+1);float t=torso(p,0);float fa=.016f*sinf(s*78+3.2f*sinf(a*1.5f+.4f)+4*noi(mul(p,3)))+.007f*sinf(s*160+a*3);float o=.030f+fa+.022f*(1-ss(0,.10f,fabsf(s)))+.006f*noi(mul(p,14));
 float rag=w+.022f*(noi(mul(p,16))-.5f)+.05f*(noi(mul(p,5))-.5f);float d=smax(fabsf(t-o)-.0085f,fabsf(s)-rag,.012f);float loch=len(v((p.x+.18f)*1.4f,(p.y-1.55f),(p.z-.3f)))-.035f+.05f*(noi(mul(p,30))-.5f);d=smax(d,-loch,.006f);return d*.8f;}
F brosche(V p){V n=nrm(v(.10f,.42f,.90f)),r=nrm(v(1,-.1f,-.06f));r=nrm(sub(r,mul(n,dot(r,n))));V u=cross(n,r);V q=sub(p,v(.265f,1.80f,.262f));q=v(dot(q,r),dot(q,u),dot(q,n));float d=box(q,v(.105f,.076f,.026f),.024f);V t=sub(q,v(-.045f,-.085f,0));float tr=mx(mx(fabsf(t.x-.012f)-.035f*ss(-.055f,.03f,t.y)*1.0f,-t.y-.05f),fabsf(t.z)-.022f);tr=mx(tr,t.y-.03f);d=smin(d,tr*.8f,.006f);float in=box(sub(q,v(0,0,.026f)),v(.086f,.057f,.009f),.008f);d=smax(d,-in,.004f);for(int i=-1;i<2;i++)d=mn(d,len(sub(q,v(.046f*i,0,.016f)))-.0165f);return d+beule(p)*.3f;}
/* ---------- Heiligenschein ---------- */
F schein(V p,float*k){V q=sub(p,v(0,3.40f,-.07f));float c=cosf(.10f),s=sinf(.10f);q=v(c*q.x-s*q.y,s*q.x+c*q.y,q.z);c=cosf(.2f);s=sinf(.2f);q=v(q.x,c*q.y-s*q.z,s*q.y+c*q.z);float a=atan2f(q.z,q.x);float R=sqrtf(q.x*q.x+q.z*q.z)-.43f;float e=sqrtf(R*R+q.y*q.y*.8f);float d=e-.047f;d-=.006f*ss(.4f,.9f,sinf(a*24))*ss(.02f,.0f,fabsf(q.y));d=smin(d,sqrtf((R-.045f)*(R-.045f)+q.y*q.y)-.013f,.01f);d=smin(d,sqrtf((R+.045f)*(R+.045f)+q.y*q.y)-.013f,.01f);
 float w=a-.95f;if(w>3.1416f)w-=6.2832f;if(w<-3.1416f)w+=6.2832f;d=smax(d,.135f-fabsf(w)*.43f+.12f*(flint(p,13)-.45f),.003f);w=a+2.15f;d=smax(d,.022f-fabsf(w)*.43f+.05f*(flint(p,18)-.45f),.003f);d+=.030f*ss(.55f,.75f,fbm(mul(p,6),2))*flint(p,16)+.004f*(noi(mul(p,40))-.5f);float f,g;wor(mul(p,8),&f,&g);if(k)*k=g/8;return d+.014f*ss(.009f,0,g/8);}
/* ---------- Wirbel, Brocken ---------- */
static float P[64];
F wirbel(V q){/* Größe 1, y = Achse, -z = hinten */ float R=sqrtf(q.x*q.x+q.z*q.z);float d=smax(R-.40f+.07f*cosf(cl(q.y,-.3f,.3f)*10.4f),fabsf(q.y)-.27f,.07f);d=smin(d,cap(q,v(0,.02f,-.3f),v(0,-.28f,-.92f),.15f,.075f),.12f);V s=v(fabsf(q.x),q.y,q.z);d=smin(d,cap(s,v(.25f,.03f,-.18f),v(.78f,.12f,-.42f),.13f,.08f),.12f);d=smin(d,cap(s,v(.2f,.0f,-.28f),v(.24f,.36f,-.42f),.10f,.07f),.08f);d=smax(d,-el(q,v(0,0,-.36f),v(.10f,.6f,.09f)),.05f);return d;}
F brocken(V q,int id){float d=-1e9;for(int i=0;i<13;i++){float z=2*h1(i,id,5,7)-1,a=6.2832f*h1(i,id,6,8),r=sqrtf(1-z*z);d=smax(d,dot(q,v(r*cosf(a),z,r*sinf(a)))-(.62f+.30f*h1(i,id,7,9)),.035f);}return d;}
/* ---------- Sockel, Säulen ---------- */
F sockel(V p){float R=sqrtf(p.x*p.x+p.z*p.z),a=atan2f(p.z,p.x);float d=smax(R-1.36f,mx(p.y-.0f,-.36f-p.y),.035f);d=smin(d,smax(R-1.46f,mx(p.y+.225f,-.40f-p.y),.03f),.01f);d=smin(d,smax(R-1.41f,fabsf(p.y+.045f)-.035f,.02f),.012f);
 float w=(p.y+.205f)/.115f;if(w>0&&w<1&&R>1.2f)d-=.018f*maeander(a*26/6.2831853f+60,1-w);
 if(p.y>-.06f){d+=.016f*ss(.020f,.008f,fabsf(R-1.13f))+.010f*ss(.012f,.004f,fabsf(R-1.24f));float n=a*24/6.2831853f;n=n-roundf(n);if(R>.93f&&R<1.10f)d+=.010f*ss(.010f,.004f,fabsf(n)*6.2831853f/24*R);d+=.010f*ss(.012f,.004f,fabsf(R-.90f));}
 float f,g;wor(add(mul(p,1.9f),v(.3f,.5f,.8f)),&f,&g);g/=1.9f;d+=.022f*ss(.012f,0,g+.02f*noi(mul(p,6)))*ss(.4f,.5f,noi(add(mul(p,1.5f),v(8,0,3))));
 float c=.13f*ss(.60f,.74f,fbm(add(mul(p,2.3f),v(2,4,1)),2))*ss(1.15f,1.4f,R)*(.5f+flint(p,5));d+=c;d+=.006f*(fbm(mul(p,12),3)-.5f)+.003f*(noi(mul(p,60))-.5f);return d;}
F saeule(V p,float top){float R=sqrtf(p.x*p.x+p.z*p.z),a=atan2f(p.z,p.x);float d=R-.40f+.03f*powf(fabsf(cosf(a*10)),.6f)-.0f;d=smax(d,p.y-top+.5f*(flint(p,2.6f)-.45f)+.35f*p.x,.01f);d=smin(d,smax(R-.52f,p.y-.18f,.05f),.04f);d=smin(d,box(sub(p,v(0,-.02f,0)),v(.6f,.1f,.6f),.02f),.01f);d+=.05f*ss(.58f,.72f,fbm(mul(p,2.5f),3))+.012f*(fbm(mul(p,9),3)-.5f);return d;}
F zahn(V p){/* Zahnreihen */ float d=1e9;for(int o=0;o<2;o++){float y0=o?2.118f:2.198f;for(int i=-4;i<4;i++){float a=(i+.5f)*(o?.158f:.172f);float R=o?.212f:.220f;V c=v(R*sinf(a),y0+(o?-.004f:.004f)*fabsf(i+.5f),.185f+R*cosf(a)*.96f);if(!o&&i==1)c.y+=.013f;if((o&&i==-2)||i==-4||i==3)continue;V q=sub(p,c);float cs=cosf(a),sn=sinf(a);q=v(cs*q.x-sn*q.z,q.y,sn*q.x+cs*q.z);q.x+=.12f*q.y*((i&1)?1:-1);float e=box(q,v(o?.0165f:.0195f,.032f,.014f),.009f);e+=.004f*(noi(mul(p,50))-.5f);if(!o&&i==-1)e=smax(e,-(q.y+.018f+q.x*.7f)+0,.003f);d=mn(d,e);}
  d=mn(d,smax(fabsf(sqrtf(p.x*p.x+(p.z-.185f)*(p.z-.185f)*1.08f)-(o?.186f:.194f))-.017f,mx(fabsf(p.y-(o?2.082f:2.236f))-.022f,mx(fabsf(p.x)-.105f,.30f-p.z)),.01f));}return d;}
static int ID;
static float f(int t,V p){switch(t){case 0:return koerper(p);case 1:return arm(p,1);case 2:return arm(p,0);case 3:return schiene(p,1);case 4:return schiene(p,0);case 5:return tuch(p);case 6:return brosche(p);case 7:return schein(p,0);
 case 8:{float s=P[0];V q=mul(p,1/s);float d=wirbel(q)*s;V r=add(p,v(ID*1.7f,ID*.9f,0));return d+.012f*ss(.52f,.7f,fbm(mul(r,9),2))*flint(r,18)+.004f*(noi(mul(r,45))-.5f);}
 case 9:{float s=P[0];V r=add(p,v(ID*2.3f,0,ID*1.1f));return brocken(mul(p,1/s),ID)*s+.014f*mn(s*8,1)*ss(.5f,.7f,fbm(mul(r,8),2))*flint(r,16)+.004f*(noi(mul(r,40))-.5f);}
 case 10:return sockel(p);case 11:return saeule(p,P[0]);case 12:return zahn(p);}return 1;}
void setp(int id,float a){ID=id;P[0]=a;}
void grid(int t,const float*lo,float h,int nx,int ny,int nz,float*o){
#pragma omp parallel for schedule(dynamic,2)
 for(int i=0;i<nx;i++)for(int j=0;j<ny;j++){float*q=o+((size_t)i*ny+j)*nz;for(int k=0;k<nz;){float d=f(t,v(lo[0]+i*h,lo[1]+j*h,lo[2]+k*h));q[k++]=d;float g=fabsf(d);if(g>.12f){int n=(g-.09f)*.55f/h;while(n-->0&&k<nz)q[k++]=d;}}}}
/* Merkmale je Eckpunkt: 0 Rissabstand mal Maske */
void attr(int t,const float*p,int n,float*o){
#pragma omp parallel for schedule(static,4096)
 for(int i=0;i<n;i++){V q=v(p[3*i],p[3*i+1],p[3*i+2]);if(t<3){float m=rmask(q);o[i]=m>0?m*ss(.0085f,.0015f,riss(q)):0;}else if(t==7){float k;schein(q,&k);o[i]=ss(.0085f,.001f,k);}else if(t==10){float R=sqrtf(q.x*q.x+q.z*q.z);o[i]=q.y>-.05f?ss(.016f,.006f,fabsf(R-1.13f)):0;}else if(t==9){V r=add(mul(q,1.7f),v(ID*.7f,ID*.3f,0));o[i]=ID%3?0:ss(.013f,.003f,riss(r));}else o[i]=0;}}
