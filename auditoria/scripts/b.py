import sys,glob,os,re,math,collections
exec(open(sys.argv[3],encoding='utf-8').read().split("for f in sorted")[0])
cur=sys.argv[1]; F=sys.argv[2]
def xf(e,x,y):
    rot=e.get('rot') or 'R0'; a=math.radians(float(rot.lstrip('SMR') or 0))
    if 'M' in rot: x=-x
    s=-1 if 'M' in rot else 1
    X=x*math.cos(a)-y*math.sin(a) if 'M' not in rot else x*math.cos(a)+y*math.sin(a)
    Y=x*math.sin(a)+y*math.cos(a) if 'M' not in rot else -x*math.sin(a)+y*math.cos(a)
    return round(float(e.get('x'))+X,2),round(float(e.get('y'))+Y,2)
for f in sorted(glob.glob(cur+'/*.fbrd')):
    r=load(f); b=r.find('drawing/board'); t=os.path.basename(f).split('.')[0]
    pk={(l.get('name'),p.get('name')):p for l in b.iter('library') for p in l.iter('package')}
    print('==',t)
    for e in b.iter('element'):
        p=pk[(e.get('library'),e.get('package'))]; n=e.get('name')
        pads=[q for q in p if q.tag in('pad','smd')]
        if n in('J1','J2','J3','J4','J5','JS1') and len(pads)>=12:
            d={q.get('name'):xf(e,float(q.get('x')),float(q.get('y'))) for q in pads}
            print(' ',n,pads[0].tag,e.get('rot'),'p1',d.get('1'),'p2',d.get('2'),'p11',d.get('11'))
        if n in('U1','U3','U$1','J3') and t!='_Backplane':
            print('  pkg',n,[(q.get('name'),float(q.get('x')),float(q.get('y'))) for q in pads][:16])
    for l in b.iter('library'): pass
    for s in b.iter('signal'):
        for w in s.findall('wire'):
            if w.get('layer')=='19': print('  air',s.get('name'),[w.get(k) for k in('x1','y1','x2','y2')]) if t=='_Backplane' else None
for f in sorted(glob.glob(cur+'/*.fsch')):
    r=load(f)
    for l in r.iter('library'):
        for ds in l.iter('deviceset'):
            if ds.get('name').startswith(('RFM','XIAO','ESP','ICM','GY','CON10','S6B')):
                for c in ds.iter('connect'): print(ds.get('name'),c.get('pin'),c.get('pad'),end='; ')
                print()
# barrido de texto en todas las versiones
for f in glob.glob(F+'/_[OBPA]*.f[bs]*'):
    b=os.path.basename(f)
    if not re.match(r'_(OBCC|Backplane|PDS|ADS|AMS)\.',b): continue
    if not zipfile.is_zipfile(f): print("no-zip",b); continue
    r=load(f); s=ET.tostring(r,encoding='unicode')
    h=sorted(set(re.findall(r'MPU-?6050|BMP-?280|BME-?280|ICM-?20948|915|BAT\+|RFM9\d\w?-?\d*',' '.join([x.get(k,'') for x in r.iter() if x.tag in('part','element','attribute','text','signal','net','pad','connect') for k in('name','value','deviceset','pin')]+[x.text or '' for x in r.iter('text')]))))
    if h and b.startswith(('_OBCC','_AMS','_ADS')): print(b.split('.')[0],b.split('.')[1][:8],h)
    if b.startswith('_OBCC') and f.endswith('brd'):
        for s in r.iter('signal'):
            pr=[c.get('element')+'.'+c.get('pad') for c in s.findall('contactref')]
            if 'U1.6' in pr or 'U3.12' in pr or any('BAT' in q.upper() for q in pr) or s.get('name')=='+3.3V': print('   ',b.split('.')[1][:8],s.get('name'),pr)
