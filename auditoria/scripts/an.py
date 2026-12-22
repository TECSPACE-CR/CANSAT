import sys,zipfile,glob,os,io,collections,math
import xml.etree.ElementTree as ET
def load(f):
    x=[]
    def w(z):
        for n in z.namelist():
            d=z.read(n)
            if d[:2]==b'PK': w(zipfile.ZipFile(io.BytesIO(d)))
            elif b'<eagle' in d[:600]: x.append(d)
    w(zipfile.ZipFile(f)); return ET.fromstring(x[0])
for f in sorted(glob.glob(sys.argv[1]+'/*')):
    r=load(f); print('\n=====',os.path.basename(f)[1:].split('-')[0],f[-4:])
    if f.endswith('fbrd'):
        b=r.find('drawing/board')
        els={e.get('name'):e for e in b.iter('element')}
        pts=[]
        for w in b.find('plain') or []:
            if w.get('layer')=='20':
                if w.tag=='wire': pts+=[(float(w.get('x1')),float(w.get('y1'))),(float(w.get('x2')),float(w.get('y2')))]
                elif w.tag=='circle': c,d,q=(float(w.get(k)) for k in('x','y','radius'));pts+=[(c-q,d-q),(c+q,d+q)];print(' circulo20 r',q)
        pkgs={(l.get('name'),p.get('name')):p for l in b.iter('library') for p in l.iter('package')}
        for n,e in els.items():
            p=pkgs.get((e.get('library'),e.get('package')))
            k=sum(1 for w in p if w.get('layer')=='20') if p is not None else 0
            if k: print(' contorno en package',n,e.get('package'),k)
        if pts:
            X,Y=zip(*pts); print(' contorno plain %.2f x %.2f mm, segs %d'%(max(X)-min(X),max(Y)-min(Y),len(pts)//2))
        else: print(' sin contorno en plain')
        ds=b.find('designrules')
        P={p.get('name'):p.get('value') for p in ds.findall('param')}
        print(' DRC',ds.get('name'),{k:P.get(k) for k in('layerSetup','msWidth','mdWireWire','msDrill','mdCopperDimension')})
        wid=collections.Counter(); lay=collections.Counter(); air=[]
        for s in b.iter('signal'):
            for w in s.findall('wire'):
                if w.get('layer')=='19': air.append(s.get('name'))
                else: wid[float(w.get('width'))]+=1; lay[w.get('layer')]+=1
        print(' anchos',dict(wid),'capas pistas',dict(lay),'vias',len(b.findall('.//signal/via')),'poligonos',[(s.get('name'),p.get('layer')) for s in b.iter('signal') for p in s.findall('polygon')])
        print(' airwires',len(air),dict(collections.Counter(air)))
        for n,e in els.items():
            print('  E',n,'|',e.get('value'),'|',e.get('package'),'|',e.get('library'),'|(%.1f,%.1f) %s'%(float(e.get('x')),float(e.get('y')),e.get('rot') or ''))
        pad={}
        for s in b.iter('signal'):
            for c in s.findall('contactref'): pad[(c.get('element'),c.get('pad'))]=s.get('name')
        for n,e in els.items():
            p=pkgs.get((e.get('library'),e.get('package')))
            names=[q.get('name') for q in p if q.tag in('pad','smd')]
            if n.startswith('J') or n.startswith('U'):
                print('  N',n,' '.join(f"{q}={pad.get((n,q),'-')}" for q in names[:44]))
    else:
        s=r.find('drawing/schematic')
        parts=s.findall('parts/part')
        print(' hojas',len(s.findall('sheets/sheet')))
        print(' partes',', '.join(f"{p.get('name')}:{p.get('value') or p.get('deviceset')}[{p.get('library')}]" for p in parts if not p.get('name').startswith(('SUPPLY','FRAME','+','GND'))))
        for n in s.iter('net'):
            pr=[f"{c.get('part')}.{c.get('pin')}" for c in n.iter('pinref') if not c.get('part').startswith(('SUPPLY','+','GND','FRAME'))]
            print('  n',n.get('name'),' '.join(pr))
