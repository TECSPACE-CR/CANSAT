import sys,zipfile,re,glob
f=glob.glob(sys.argv[1]+'/'+sys.argv[2]+'*')[0]
z=zipfile.ZipFile(f)
for n in ['Manifest.dat','Properties.dat','ComponentReferenceData.json','PCB Document Asset[Active]/Manifest.dat']:
    if n in z.namelist():
        d=z.read(n); print('##',n,len(d))
        print(re.sub(r'[^\x20-\x7e]+','|',d[:1200].decode('utf-8','replace')))
