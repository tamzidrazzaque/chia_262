import json,glob
d=json.load(open(sorted(glob.glob('work/ub/ub4p.prof.*'))[-1]))
rtl={'VS':(1660,1967),'VL':(843,904),'VM':(1461,1222),'C5':(739,634),'C12':(1180,763),'C40':(998,1003)}
for l in d['loops']:
    k=l['key'].split(':')[0][2:]
    if k.endswith('R'):
        b=k[:-1]; print(b,'R model %d rtl %d | d8 model %+d rtl %+d | d4 %+d d2 %+d'%(l['mR']/2,rtl[b][0],(l['mU'][2]+l['dU'][2]-l['mR'])/2,rtl[b][1]-rtl[b][0],(l['mU'][1]+l['dU'][1]-l['mR'])/2,(l['mU'][0]+l['dU'][0]-l['mR'])/2))
