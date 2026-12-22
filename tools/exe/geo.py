import sys; sys.path[:0]=['tools/exe']
import pefile,resfmt
p=pefile.PE(sys.argv[1]); want=set(map(int,sys.argv[2:]))
for t in p.DIRECTORY_ENTRY_RESOURCE.entries:
    if t.id!=5: continue
    for e in t.directory.entries:
        if e.id not in want: continue
        s=e.directory.entries[0].data.struct; d=resfmt.parse_dialog(p.get_data(s.OffsetToData,s.Size))
        print('D',e.id,d.cx,d.cy,' '.join(f"{n}:{it.id&0xffff}@{it.x},{it.y},{it.cx},{it.cy}{'c%x'%it.cls if isinstance(it.cls,int) and it.cls!=0x82 else '' if isinstance(it.cls,int) else it.cls[:6]}'{str(it.title)[:14]}'" for n,it in enumerate(d.items)))
