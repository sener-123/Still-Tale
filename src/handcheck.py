"""Audit the physical pad shapes and matching SKU in both native exports."""
from pathlib import Path
import csv,json,math,zipfile
from collections import Counter
from preview import read_doc
from data import parts
from verify_online import records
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

def stock_lands(archive,code):
    """Read the original unrotated land geometry in mil from JLCEDA."""
    src=json.loads(archive.read(code+'.json'))
    assert src['d']['otherProperty']['Supplier Part']==code
    pads={str(b['num']):b for a,b in records(src['footprint']) if a['type']=='PAD'}
    assert set(pads)=={'1','2'},code
    for pad in pads.values():
        assert pad['defaultPad']['padType']=='RECT' and not pad.get('hole') and not pad.get('padAngle'),code
    a,b=pads['1'],pads['2']
    assert a['defaultPad']==b['defaultPad'] and a['centerY']==b['centerY']==0,code
    assert a['centerX']==-b['centerX'] and b['centerX']>0,code
    return tuple(.0254*x for x in (a['defaultPad']['width'],a['defaultPad']['height'],2*b['centerX']))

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
with zipfile.ZipFile(root/'src/library.zip') as library:
    lands={code:stock_lands(library,code) for code in {parts[r]['lcsc'] for r in refs}}
lots=Counter();rows=[];dimensions={}
for r in refs:
    p=parts[r]
    w,h,pitch=lands[p['lcsc']]
    size=dict(width_mm=round(w,6),height_mm=round(h,6),pitch_mm=round(pitch,6),gap_mm=round(pitch-w,6))
    assert dimensions.setdefault(p['fp'],size)==size,r
    for props in sch[r],pcb[r]:
        assert props['FootprintName']==p['fp'] and props['Supplier Footprint']==p['fp'][1:],r
        assert props['Supplier Part']==p['lcsc'] and props['Manufacturer Part']==p['mpn']
        assert props['Assembly Label']==p['value']
    a,c=pmap[r,'1'],pmap[r,'2']
    x,y=b['components'][r]['origin']
    angle=b['components'][r]['angle']
    rw,rh=(h,w) if angle%180 else (w,h)
    theta=math.radians(angle)
    for sign,pad in ((-1,a),(1,c)):
        assert not pad['hole'] and not pad['oval'] and pad['layer']==1,r
        assert abs(pad['w']-rw)<1e-6 and abs(pad['h']-rh)<1e-6,r
        # The viewer measures down from the board top. Allow two 5-decimal roundings.
        dx=sign*pitch/2*math.cos(theta)
        dy=-sign*pitch/2*math.sin(theta)
        assert abs(pad['x']-x-dx)<2e-5 and abs(pad['y']-y-dy)<2e-5,r
    assert abs(center(a,c)-pitch)<2e-5 and pitch>w,r
    if p['fp'] not in ('R0603','C0603'):continue
    dist,other=nearest(r)
    rows.append([r,p['value'],p['lcsc'],p['mpn'],p['fp'],round(x,5),round(b['h']-y,5),angle,
                 round(w,6),round(h,6),round(pitch,6),round(pitch-w,6),dist,other,'OK'])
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
           all_rc_pads_checked=len(refs)*2,land_source='eda.lib_Footprint.getDocumentSource',native_lands=dimensions,
           min_envelope_gap_mm=min((nearest(r)[0],r,nearest(r)[1]) for r in parts),
           reference='Nominal area of component body and pads, excluding lettering and solder tolerances.',
           decoupling_to_nearest_soc_supply_mm=distances,
           r73={'source':'eda.lib_Device.getByLcscIds','code':'C482861','manufacturer_part':'RC0603FR-074R53L','power_mW':100,'tolerance_percent':1})
(rep/'handcheck.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
print(json.dumps(stats,ensure_ascii=False))
