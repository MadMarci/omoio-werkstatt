"""Listet oder entpackt ein SWAP-Force-Archiv (.pak).
Aufruf: python archiv_lesen.py datei.pak [Zielordner]"""
import sys,struct,zlib,lzma,os
def load(p):
    b=open(p,'rb').read(); u=lambda o:struct.unpack_from('>I',b,o)[0]; n,al,nt=u(12),u(16),u(0x2c); R=[]
    for i in range(n):
        s=nt+u(nt+4*i); name=b[s:b.index(b'\0',s)].decode('latin1'); _,st,sz,mode=struct.unpack_from('>4I',b,0x38+4*n+i*16); out=b'';pos=st;raw=0
        if mode==0xffffffff: out=b[st:st+sz]
        else:
            t=mode>>24
            while len(out)<sz and pos+2<len(b):
                k=min(0x8000,sz-len(out)); c=struct.unpack_from('<H',b,pos)[0]
                try:
                    if t==0x20:
                        if b[pos+2]!=0x5d: raise zlib.error()
                        r=lzma.LZMADecompressor(lzma.FORMAT_RAW,filters=[{'id':lzma.FILTER_LZMA1,'dict_size':0x8000,'lc':3,'lp':0,'pb':2}]).decompress(b[pos+7:pos+7+c],k); h=7
                    else: r=zlib.decompressobj(-15).decompress(b[pos+2:pos+2+c]); h=2
                    if len(r)!=k: raise zlib.error()
                    out+=r; pos+=h+c
                except (zlib.error,lzma.LZMAError): out+=b[pos:pos+k]; pos+=k; raw+=1
                pos=(pos+al-1)//al*al
        R.append((name,out,len(out)==sz,raw))
    return R
if __name__=='__main__':
  if len(sys.argv)<2: sys.exit(__doc__)
  for name,inhalt,ok,_ in load(sys.argv[1]):
    print(('ok   ' if ok else 'DEFEKT'),len(inhalt),name)
    if len(sys.argv)>2:
      teile=[t for t in name.replace('/','\\').split('\\') if t not in('','.','..') and ':' not in t]
      ziel=os.path.join(sys.argv[2],*teile); os.makedirs(os.path.dirname(ziel),exist_ok=True); open(ziel,'wb').write(inhalt)
