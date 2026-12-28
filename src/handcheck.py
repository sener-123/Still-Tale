"""Audit the physical pad shapes and matching SKU in both native exports."""
from pathlib import Path
import csv,json,math,itertools,re
from collections import Counter
from preview import read_doc
from data import parts
root=Path(__file__).resolve().parents[1]; rep=root/'reports'
b=read_doc(root/'StillFrame/pcb/StillFrame F.epcb2')
def js(s):return json.loads((rep/s).read_text('utf8'))
def gap(a,b):
    return round(math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0)),5)
def center(a,b):return round(math.hypot(a['x']-b['x'],a['y']-b['y']),5)
def nearest(r):
    rect=b['components'][r]['body']
    return min((gap(rect,q['body']),k) for k,q in b['components'].items() if k!=r)
def byref(f):
    return {q['props']['Designator']:q['props'] for q in js(f)['components'].values()}
sch,pcb=byref('sch_netlist.json'),byref('pcb_netlist.json')
pmap={(p['ref'],p['num']):p for p in b['pads'] if p['ref']}
refs=[r for r,p in parts.items() if p['kind'] in ('C','R')]
refs.sort(key=lambda r:(r[0],int(r[1:])))
counts=Counter(parts[r]['fp'] for r in refs)
assert counts==dict(R0603=42,C0603=45,C0805=13,C1206=1)
assert all('0402' not in r['fp'] for r in parts.values())
assert min(nearest(r)[0] for r in parts)>=.50
assert {r for r in refs if parts[r]['fp']=='C0805'}==set('C1 C2 C4 C5 C24 C25 C26 C27 C34 C37 C38 C52 C67'.split())
assert parts['C72']['fp']=='C1206' and parts['C72']['lcsc']=='C50254'
lots=Counter();rows=[]
for r in refs:
    p=parts[r]
    if p['fp'] not in ('R0603','C0603'):continue
    w,h,pitch=(.975,.95,1.825) if p['kind']=='R' else (1.075,.95,1.725)
    for props in sch[r],pcb[r]:
        assert props['FootprintName']==p['fp'] and props['Supplier Footprint']=='0603'
        assert props['Supplier Part']==p['lcsc'] and props['Manufacturer Part']==p['mpn']
        assert props['Assembly Label']==p['value']
    a,c=pmap[r,'1'],pmap[r,'2']
    for pad in (a,c):
        assert not pad['hole'] and not pad['oval']
        assert sorted((round(pad['w'],5),round(pad['h'],5)))==sorted((w,h)),r
    assert abs(center(a,c)-pitch)<1e-5 and abs(w+pitch-2.8)<1e-5
    dist,other=nearest(r)
    x,y=b['components'][r]['origin']
    rows.append([r,p['value'],p['lcsc'],p['mpn'],p['fp'],round(x,5),round(b['h']-y,5),b['components'][r]['angle'],w,h,pitch,round(pitch-w,3),dist,other,'OK'])
    lots[p['lcsc']]+=1
assert len(rows)==87
for props in sch['R73'],pcb['R73']:
    assert props['Supplier Part']=='C482861' and props['Manufacturer Part']=='RC0603FR-074R53L'
    assert props['Value']=='4.53Ω' and props['Power(Watts)']=='100mW' and props['Tolerance']=='±1%'
with (rep/'hand-solder.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['位号','图面标注','立创编号','厂家料号','封装','X_mm','Y_mm','逆时针角度','单焊盘长_mm','单焊盘宽_mm','焊盘中心距_mm','内隙_mm','邻件包络净距_mm','最近邻件','回读结果'])
    writer.writerows(sorted(rows,key=lambda r:(-lots[r[2]],r[2],int(r[0][1:]))))
distances={}
for i in range(11,24):
    key=f'C{i}'
    a=pmap[key,'1']
    distances[key]=min((center(a,p),'U1.'+n) for (r,n),p in pmap.items() if r=='U1' and p['net']==a['net'])
stats=dict(passive_footprints=counts,passives_0603=len(rows),lots_0603=len(lots),passive_pads_checked=len(rows)*2,
           min_envelope_gap_mm=min((nearest(r)[0],r,nearest(r)[1]) for r in parts),
           reference='Nominal area of component body and pads, excluding lettering and solder tolerances.',
           decoupling_to_nearest_soc_supply_mm=distances,
           r73={'source':'eda.lib_Device.getByLcscIds','code':'C482861','manufacturer_part':'RC0603FR-074R53L','power_mW':100,'tolerance_percent':1})
(rep/'handcheck.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
print(json.dumps(stats,ensure_ascii=False))
