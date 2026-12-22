"""Masked byte-pattern mapping bistro2.exe -> 3000nen.exe (no .reloc in either: mask imm/disp that look like image VAs)."""
import sys, struct, pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
sys.stdout.reconfigure(encoding='utf-8')
BASE=0x400000
class Img:
    def __init__(s, path):
        s.pe=pefile.PE(path); s.img=s.pe.get_memory_mapped_image()
        t=s.pe.sections[0]; s.tva=BASE+t.VirtualAddress; s.t=s.img[t.VirtualAddress:t.VirtualAddress+t.Misc_VirtualSize]
        s.hi=BASE+s.pe.OPTIONAL_HEADER.SizeOfImage
        s.iat={}
        for e in s.pe.DIRECTORY_ENTRY_IMPORT:
            for i in e.imports:
                s.iat[i.address]=(e.dll.decode().upper(), i.name.decode() if i.name else '#%d'%i.ordinal)
        s.byname={v:k for k,v in s.iat.items()}
    def read(s,va,n): return s.img[va-BASE:va-BASE+n]
md=Cs(CS_ARCH_X86,CS_MODE_32)
def mask(g, va, n):
    b=g.read(va,n); keep=[True]*n
    for ins in md.disasm(b,va):
        o=ins.address-va; ib=ins.bytes
        for k in range(len(ib)-3):
            v=struct.unpack_from('<I',ib,k)[0]
            if BASE<=v<g.hi:
                for j in range(4):
                    if o+k+j<n: keep[o+k+j]=False
        if (ib[0] in (0xE8,0xE9) and ins.size==5): r=1
        elif ib[0]==0x0F and 0x80<=ib[1]<=0x8F and ins.size==6: r=2
        else: r=None
        if r:
            for j in range(4):
                if o+r+j<n: keep[o+r+j]=False
    return b,keep
def find(t, b, keep, limit=3):
    best=(0,0);cur=0;st=0
    for i,k in enumerate(keep+[False]):
        if k:
            if cur==0: st=i
            cur+=1
        else:
            if cur>best[1]: best=(st,cur)
            cur=0
    a0,al=best; anc=bytes(b[a0:a0+min(al,16)]); hits=[]
    if al<4: return None
    p=t.find(anc)
    while p!=-1:
        s=p-a0
        if s>=0 and s+len(b)<=len(t) and all(not k or t[s+i]==b[i] for i,k in enumerate(keep)):
            hits.append(s)
            if len(hits)>=limit: break
        p=t.find(anc,p+1)
    return hits
def code(g,o,va):
    res=None
    for n in (24,48,96,160):
        b,keep=mask(g,va,n); h=find(o.t,b,keep)
        if h is None: continue
        if len(h)==1: return o.tva+h[0], n
        if not h: break
    for back in (16,32,64):
        b,keep=mask(g,va-back,back+48); h=find(o.t,b,keep)
        if h and len(h)==1: return o.tva+h[0]+back, -back
    return None, 0
if __name__=='__main__':
    g=Img(sys.argv[1]); o=Img(sys.argv[2])
    for a in sys.argv[3:]:
        name,_,v=a.partition('=') if '=' in a else (a,'',a)
        va=int(v,16)
        r,n=code(g,o,va)
        print(f"{name:22s} {va:#x} -> {'%#x'%r if r else 'NOT FOUND'} (len {n})")
