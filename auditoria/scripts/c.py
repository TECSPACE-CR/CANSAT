import sys,glob
exec(open(sys.argv[2],encoding='utf-8').read().split("for f in sorted")[0])
b=load(glob.glob(sys.argv[1]+'/_OBCC.4b1dbcba*')[0]).find('drawing/board')
pk={p.get('name'):p for p in b.iter('package')}
net={(c.get('element'),c.get('pad')):s.get('name') for s in b.iter('signal') for c in s.findall('contactref')}
for e in b.iter('element'):
    print(e.get('name'),e.get('value'),e.get('package'),e.get('library'),e.get('rot'))
    if e.get('name')=='U2': print(' ',[(q.get('name'),q.get('x'),q.get('y'),net.get(('U2',q.get('name')),'-')) for q in pk[e.get('package')] if q.tag in('pad','smd')])
