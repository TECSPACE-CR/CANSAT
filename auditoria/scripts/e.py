import sys,glob,zipfile
exec(open(sys.argv[2],encoding='utf-8').read().split("for f in sorted")[0])
for f in glob.glob(sys.argv[1]+'/_*.fbrd')+glob.glob(sys.argv[1]+'/_*.fsch'):
    if not f.split('/')[-1].split('\\')[-1].startswith(('_OBCC','_ModulePCB')): continue
    r=load(f); t=f.split('\\')[-1].split('.')
    for s in r.iter('signal'):
        p=[(c.get('element'),c.get('pad')) for c in s.findall('contactref')]
        x={e.get('name'):e.get('package') for e in r.iter('element')}
        hit=[a+'.'+b for a,b in p if 'XIAO' in x.get(a,'') and b in('21','22','BAT+','BAT')]
        if hit: print(t[0],t[1][:8],s.get('name'),hit,p)
    for n in r.iter('net'):
        if any('BAT' in (c.get('pin') or '') for c in n.iter('pinref')): print(t[0],t[1][:8],'net',n.get('name'),[(c.get('part'),c.get('pin')) for c in n.iter('pinref')])
