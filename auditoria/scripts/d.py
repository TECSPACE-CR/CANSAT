import sys,zipfile,glob,os,io,re,hashlib
import xml.etree.ElementTree as ET
for b in ['OBCC','Backplane','PDS','ADS','AMS']:
  for ext in ['fbrd','fsch']:
    print('==',b,ext)
    for f in glob.glob(f'{sys.argv[1]}/_{b}.*.{ext}'):
        z=zipfile.ZipFile(f)
        dt=max(i.date_time for i in z.infolist())
        x=[]
        def w(z):
            for n in z.namelist():
                d=z.read(n)
                if d[:2]==b'PK': w(zipfile.ZipFile(io.BytesIO(d)))
                elif b'<eagle' in d[:600]: x.append(d)
        w(z)
        r=ET.fromstring(x[0])
        g=[e.get('name') for e in r.iter('element')] or [e.get('name') for e in r.iter('part')]
        ds=r.find('.//designrules')
        dr=ds.get('name') if ds is not None else ''
        print(os.path.basename(f).split('.')[1][:8],'%02d-%02d %02d:%02d'%dt[1:5],dt[0],len(x),hashlib.md5(x[0]).hexdigest()[:6],dr,','.join(g[:14]))
