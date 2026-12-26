"""Zeigt den Inhalt eines SWAP-Force-Skripts (.vvl).
Aufruf: python skripte_lesen.py datei.vvl [Suchwort]"""
import struct,sys,re,collections
N0={0:'nop',2:'ldarg.0',3:'ldarg.1',4:'ldarg.2',5:'ldarg.3',6:'ldloc.0',7:'ldloc.1',8:'ldloc.2',9:'ldloc.3',10:'stloc.0',11:'stloc.1',12:'stloc.2',13:'stloc.3',0x14:'ldnull',0x15:'ldc.i4 -1',0x25:'dup',0x26:'pop',0x2a:'ret',0xdc:'endfinally',0xf2:'ldloc.0',0xf3:'ldloc.1',0xf4:'ldloc.2',0xf5:'ldloc.3',0x7a:'throw',0xf8:'adddelinplace',0xf9:'remdelinplace',0xd1:'conv.u2',0xd2:'conv.u1',0xd3:'conv.i',0xdf:'stind.i',0x8e:'ldlen'}
for i in range(9): N0[0x16+i]='ldc.i4 %d'%i
for i,n in enumerate('ldind.i1 ldind.u1 ldind.i2 ldind.u2 ldind.i4 ldind.u4 ldind.i8 ldind.i ldind.r4 ldind.r8 ldind.ref stind.ref stind.i1 stind.i2 stind.i4 stind.i8 stind.r4 stind.r8 add sub mul div div.un rem rem.un and or xor shl shr shr.un neg not conv.i1 conv.i2 conv.i4 conv.i8 conv.r4 conv.r8 conv.u4 conv.u8'.split()): N0[0x46+i]=n
for i in range(0x90,0xa3): N0[i]='elem_%02x'%i
B1={0x0e:'ldarg.s',0x0f:'ldarga.s',0x10:'starg.s',0x11:'ldloc.s',0x12:'ldloca.s',0x13:'stloc.s',0xf1:'ldloc.s'}
BR='br brfalse brtrue beq bge bgt ble blt bne.un bge.un bgt.un ble.un blt.un'.split()
FE={1:'ceq',2:'cgt',3:'cgt.un',4:'clt',5:'clt.un'}
class V:
  def __init__(s,b):
    s.b=b; h=s.h=struct.unpack_from('>10I',b,0); assert h[0]==8 and h[1]==0x28
    p=0x28; s.st=b[p:p+h[2]]; p+=h[2]
    def tab(n):
      nonlocal p; r=[]
      for _ in range(n): z=struct.unpack_from('>I',b,p)[0]; r.append(p); p+=z
      return r
    s.refs=tab(h[3]); s.fdefs=tab(h[4]); s.mm=tab(h[5]); s.pm=tab(h[6]); s.at=tab(h[7]); p+=h[8]*4; s.T=p
    t=s.t=struct.unpack_from('>20I',b,p); s.end=p+h[9]; assert t[0]==0x50
    s.str2=b[p+0x50:p+0x50+t[1]]; s.IL=p+t[4]; s.defs=[p+t[6]+i*0x54 for i in range(t[7])]; s.ff=[s.u(p+t[15]+4*i) for i in range(t[16])]
  def u(s,o): return struct.unpack_from('>I',s.b,o)[0]
  def S(s,o): return s.st[o:s.st.index(b'\0',o)].decode('latin1')
  def m(s,o): return s.S(s.u(o+4))+'::'+s.S(s.u(o+16))
  def tok(s,k):
    g=k>>16; i=(k&0xffff)>>1; T=s.refs if k&1 else s.defs
    return s.m(T[i])+('<T>' if g else '') if i<len(T) else None
  def dis(s,o):
    a=s.IL+s.u(o+0x48); n=s.u(o+0x4c); c=s.b[a:a+n]; i=0; out=[]; bad=0
    while i<n:
      at=i; op=c[i]; i+=1; x=''
      if op in N0: x=N0[op]
      elif op in B1: x='%s %d'%(B1[op],c[i]); i+=1
      elif op==0x1f: x='ldc.i4 %d'%struct.unpack_from('b',c,i); i+=1
      elif op==0x20: x='ldc.i4 %d'%struct.unpack_from('>i',c,i); i+=4
      elif op==0x22: x='ldc.r4 %g'%struct.unpack_from('>f',c,i); i+=4
      elif 0x2b<=op<=0x37: v=struct.unpack_from('b',c,i)[0]; i+=1; x='%s -> %d'%(BR[op-0x2b],i+v); bad+=not 0<=i+v<=n
      elif 0x38<=op<=0x44: v=struct.unpack_from('>i',c,i)[0]; i+=4; x='%s -> %d'%(BR[op-0x38],i+v); bad+=not 0<=i+v<=n
      elif op==0x45: k=struct.unpack_from('>I',c,i)[0]; bad+=k>500; x='switch %d'%k; i+=4+4*k
      elif op in(0x28,0x6f,0x73,0xf6): k=struct.unpack_from('>I',c,i)[0]; i+=4; r=s.tok(k); bad+=r is None; x={0x28:'call',0x6f:'callvirt',0x73:'newobj',0xf6:'adddel'}[op]+' %s'%(r or '?%x'%k)
      elif op==0xf7: x='remdel '+c[i:i+8].hex(); i+=8
      elif 0x7b<=op<=0x80: k=struct.unpack_from('>I',c,i)[0]; i+=4; r=(s.S(s.ff[k]) if op<0x7e and k<len(s.ff) else 'static#%d'%k if op>=0x7e else None); bad+=r is None; x='ldfld ldflda stfld ldsfld ldsflda stsfld'.split()[op-0x7b]+' %s'%(r or '?%x'%k)
      elif op==0x72: k=struct.unpack_from('>I',c,i)[0]; i+=4; ok=k<len(s.str2); bad+=not ok; x='ldstr %r'%(s.str2[k:s.str2.index(b'\0',k)].decode('latin1') if ok else k)
      elif op in(0x74,0x75,0x8c,0x8d,0x8f,0xa3,0xa4,0xa5,0xd0): k=struct.unpack_from('>I',c,i)[0]; i+=4; x='type_%02x #%d'%(op,k)
      elif op==0xdd: x='leave'; i+=4
      elif op==0xde: x='leave.s'; i+=1
      elif op==0xfe:
        q=c[i]; i+=1
        if q in FE: x=FE[q]
        elif q in(6,7): k=struct.unpack_from('>I',c,i)[0]; i+=4; r=s.tok(k); bad+=r is None; x='ldftn %s'%r
        elif q==0x16: x='constrained'; i+=4
        else: bad+=1; x='FE %02x ???'%q
      else: bad+=1; x='%02x ???'%op
      out.append((at,x))
    return out,bad+(i!=n)
if __name__=='__main__':
  if len(sys.argv)<2: sys.exit(__doc__)
  v=V(open(sys.argv[1],'rb').read()); such=sys.argv[2].lower() if len(sys.argv)>2 else ''
  for d in v.defs:
    o,b=v.dis(d); name=v.m(d); basis=v.IL+v.u(d+0x48)
    if such and such not in name.lower() and not any(such in x.lower() for _,x in o): continue
    print('\n'+name)
    for at,x in o: print('  %8d  %s'%(basis+at,x))
