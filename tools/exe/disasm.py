import pefile,capstone,struct,sys,re
p=pefile.PE('private-extracted/CLEAN/3000nen.exe' if len(sys.argv)<2 or sys.argv[1]!='en' else 'build/release/en/3000nen.exe'); im=p.get_memory_mapped_image(); b=0x400000
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
s=p.sections[0]; t0=b+s.VirtualAddress; code=im[s.VirtualAddress:s.VirtualAddress+s.Misc_VirtualSize]
imp={i.address:(i.name or b'?').decode() for e in p.DIRECTORY_ENTRY_IMPORT for i in e.imports}
def st(v):
    if 0x4e5000<=v<0x560000:
        m=re.match(rb'[ -~]{4,40}',im[v-b:v-b+40]); return m.group().decode() if m else ''
    return ''
def dis(a,n):
    for i in md.disasm(im[a-b:a-b+n],a):
        c=''
        for m in re.findall(r'0x[0-9a-f]+',i.op_str):
            v=int(m,16); c+=' '+imp.get(v,'')+' '+st(v)
        print(hex(i.address),i.mnemonic,i.op_str,c.strip() and ';'+c)
def calls(t): return [t0+m.start() for m in re.finditer(rb'[\xe8\xe9]',code) if m.start()+5<=len(code) and t0+m.start()+5+struct.unpack_from('<i',code,m.start()+1)[0]==t]
