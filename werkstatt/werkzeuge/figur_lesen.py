"""Zeigt Gold, Erfahrung, Spielzeit und Upgrades einer Figur (.sky) und prüft,
ob sich das Gold ändern ließe. Schreibt nichts.
Braucht: pip install pycryptodome
Aufruf: python figur_lesen.py "Chop Chop.sky" ..."""
import sys,hashlib,struct
from Crypto.Cipher import AES
S=b" Copyright (C) 2010 Activision. All Rights Reserved. "
def crc(d):
    c=0xffff
    for x in d:
        c^=x<<8
        for _ in range(8): c=((c<<1)^0x1021 if c&0x8000 else c<<1)&0xffff
    return c
def ci(f,i): return AES.new(hashlib.md5(bytes(f[:32])+bytes([i])+S).digest(),AES.MODE_ECB)
def tr(f,enc,ref=None):
    o=bytearray(f)
    for i in range(8,64):
        if i%4==3 or not any((ref or f)[i*16:i*16+16]): continue
        c=ci(f,i); b=bytes(f[i*16:i*16+16]); o[i*16:i*16+16]=c.encrypt(b) if enc else c.decrypt(b)
    return o
def blocks(s): return [b for b in range(s,64) if b%4!=3][:21]
def area(d,s): return bytearray(b''.join(d[b*16:b*16+16] for b in blocks(s)))
def headcrc(a): return crc(bytes(a[:14])+b'\5\0')
def ok(a): return any(a[:16]) and struct.unpack_from('<H',a,14)[0]==headcrc(a) and struct.unpack_from('<H',a,12)[0]==crc(a[16:64])
if len(sys.argv)<2: sys.exit(__doc__)
for p in sys.argv[1:]:
    f=open(p,'rb').read(); d=tr(f,0); A=[(s,area(d,s)) for s in(8,36)]; g=[(s,a) for s,a in A if ok(a)]
    print('==',p.split('/')[-1],'gueltige Bereiche',len(g))
    if not g: continue
    s,a=g[0] if len(g)==1 or g[1][1][9]!=(g[0][1][9]+1)&255 else g[1]
    print('  Gold',struct.unpack_from('<H',a,3)[0],'XP',int.from_bytes(a[:3],'little'),'Sek',struct.unpack_from('<I',a,5)[0],'Upgrades',bin(struct.unpack_from('<H',a,16)[0]))
    n=bytearray(d); a2=bytearray(a); struct.pack_into('<H',a2,3,12345); struct.pack_into('<H',a2,14,headcrc(a2))
    for k,b in enumerate(blocks(s)): n[b*16:b*16+16]=a2[k*16:k*16+16]
    e=tr(n,1,f); r=area(tr(e,0),s); print('  Test an Kopie: Gold ->',struct.unpack_from('<H',r,3)[0],'Pruefsummen ok',ok(r),'| Roundtrip unveraendert',bytes(tr(d,1,f))==f)
