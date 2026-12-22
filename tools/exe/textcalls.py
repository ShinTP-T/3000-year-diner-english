import pefile,struct,re
from capstone import *
p=pefile.PE('private-extracted/CLEAN/3000nen.exe');m=p.get_memory_mapped_image();B=0x400000
imp={i.name.decode():i.address for d in p.DIRECTORY_ENTRY_IMPORT for i in d.imports if i.name}
for n in ('SetDlgItemTextA','SetWindowTextA','SendDlgItemMessageA','DrawTextA','TextOutA','ExtTextOutA','MessageBoxA','SendMessageA','GetTextExtentPoint32A','GetTextExtentPointA','TabbedTextOutA','GrayStringA','AppendMenuA','InsertMenuA','ModifyMenuA','CreateFontA','CreateFontIndirectA'):
    a=imp.get(n)
    if a: print(n,[hex(B+x.start()-2) for x in re.finditer(re.escape(struct.pack('<I',a)),m)])
    else: print(n,'not imported')
md=Cs(CS_ARCH_X86,CS_MODE_32)
def fn(a):
    while not(m[a-B:a-B+3]==b'\x55\x8b\xec' and m[a-B-1] in(0xc3,0xcc,0,0x90,4,8,0xc,0x10,0x14,0x18,0x20)): a-=1
    return a
a=fn(0x40b0a7);print('chart fn',hex(a))
n=0
for i in md.disasm(m[a-B:0x40b900-B],a):
    print(f'{i.address:x} {i.bytes.hex():14} {i.mnemonic} {i.op_str}'); n+=1
    if i.mnemonic=='ret' and i.address>0x40b0a7: break
