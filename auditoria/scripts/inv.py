import sys,os,re,glob,zipfile,io,datetime
import xml.etree.ElementTree as ET
def walk(data,pre=''):
    z=zipfile.ZipFile(io.BytesIO(data))
    for n in z.namelist():
        d=z.read(n)
        if d[:2]==b'PK':
            yield from walk(d,pre+n+'!')
        else: yield pre+n,d
src=sys.argv[1]
for f in sorted(glob.glob(os.path.join(src,'_[OBPA]*.f?????'[:0]+'_*'))):
    b=os.path.basename(f)
    if not b.endswith(('.fbrd','.fsch')): continue
    mt=datetime.datetime.fromtimestamp(os.path.getmtime(f)).strftime('%m-%d %H:%M')
    info=[]
    for n,d in walk(open(f,'rb').read()):
        if d.lstrip()[:5]==b'<?xml' and b'<eagle' in d[:600]:
            r=ET.fromstring(d)
            dr=r.find('drawing')
            k='brd' if dr.find('board') is not None else 'sch' if dr.find('schematic') is not None else 'lib'
            ne=len(dr.findall('.//element')) or len(dr.findall('.//part'))
            ns=len(dr.findall('.//signal'))or len(dr.findall('.//net'))
            u=sum(1 for w in dr.findall('.//signal/wire') if w.get('layer')=='19')
            nw=sum(1 for w in dr.findall('.//signal/wire') if w.get('layer')!='19')
            info.append(f"{n[-30:]} {k} el={ne} net={ns} air={u} wires={nw} v={r.get('version')}")
        elif n.lower().endswith(('.json','manifest','.dat','.txt')) or 'version' in n.lower():
            info.append(f"[{n[-60:]} {len(d)}]")
    print(b[:b.index('.')],b.split('.')[1][:8],b[-4:],mt,os.path.getsize(f),'\n   ','\n    '.join(info))
