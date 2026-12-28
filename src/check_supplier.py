"""Compare local board catalog to both independent JLCEDA netlist exports and the purchase BOM."""
from pathlib import Path
from collections import Counter
import csv,json,re
base=Path(__file__).resolve().parents[1]
out=base/'reports'
def js(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def read(f):
    with (out/f).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))
cat=js(base/'src/catalog.json')
reg=js(base/'src/registry.json')
assert set(reg)==set(cat)
assert all(v['footprintName'] for v in reg.values())
maps=[]
for side in ('sch','pcb'):
    arr=js(out/(side+'_netlist.json'))['components'].values()
    maps.append({x['props']['Designator']:x['props'] for x in arr})
sku={ref:k for k,p in cat.items() for ref in p['refs']}
warnings=js(out/'sch_drc.json')
warned={p['name'].split('(')[0] for w in warnings if w['rule']=='ATTRMATCHCODE' for p in w['primitives']}
assert len(sku)==len(maps[0])==len(maps[1])==134 and set(sku)==set(maps[0])==set(maps[1])
assert not warnings and not warned
manifest=read('JLC-BOM.csv')
assert len(manifest)==len(cat)==52
assert {q['LCSC Part #']:int(q['Quantity']) for q in manifest}==Counter(sku.values())
assert {q['商品编号']:int(q['数量']) for q in read('LCSC-order.csv')}==Counter(sku.values())
assert {ref:q['LCSC Part #'] for q in manifest for ref in q['Designator'].split(',')}==sku
assert {ref:q['立创编号'] for q in read('BOM.csv') for ref in q['位号'].split()}==sku
assert all(q['Manufacturer Part']==cat[q['LCSC Part #']]['Manufacturer Part'] for q in manifest)
assert all(q['Footprint']==reg[q['LCSC Part #']]['footprintName'] for q in manifest)
assert all(q['工程封装']==reg[q['立创编号']]['footprintName'] for q in read('BOM.csv'))
assert all(q['Footprint']==reg[sku[q['Designator']]]['footprintName'] for q in read('position.csv'))
rows=[]
for ref in sorted(sku,key=lambda x:(re.match('[A-Z]+',x)[0],int(re.search('[0-9]+',x)[0]))):
    code=sku[ref];a,b=[m[ref] for m in maps]
    assert re.fullmatch('C[0-9]+',code)
    for k in ['Supplier','Supplier Part','Manufacturer','Manufacturer Part','Value','Supplier Footprint']:
        assert (a.get(k) or '')==(b.get(k) or '')==(cat[code].get(k) or ''),(ref,code,k)
    assert a['FootprintName']==b['FootprintName']==reg[code]['footprintName'],(ref,code)
    assert a['Name']==reg[code]['nameSource']
    assert a['Add into BOM']=='yes' and a['Convert to PCB']=='yes'
    for k,v in cat[code].items():
        if k!='refs' and v:assert a.get(k)==b.get(k)==v,(ref,k,v)
    rows.append([ref,a['Assembly Label'],code,a['Supplier Part'],b['Supplier Part'],a['Manufacturer'],a['Manufacturer Part'],a['FootprintName'],a['Supplier Footprint'],'OK','ATTRMATCHCODE' if ref in warned else ''])
with (out/'supplier-check.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['位号','图面标注','目录编号','原理图读回','PCB 读回','厂家','厂家型号','工程与库封装名','商城封装','采购字段比对','原生检查警告'])
    w.writerows(rows)
with (out/'catalog-check.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['立创编号','用量','位号','库器件','厂家','厂家型号','库封装名','器件UUID','库封装UUID','两侧属性'])
    for code,v in cat.items():
        z=reg[code]
        w.writerow([code,len(v['refs']),' '.join(v['refs']),z['device'],v['Manufacturer'],v['Manufacturer Part'],z['footprintName'],z['deviceUuid'],z['footprintUuid'],'OK'])
stats=dict(total=len(rows),distinct_lcsc_numbers=len(cat),missing=0,mismatched=0,attribute_warning_groups=len(warnings),affected_references=len(warned))
print(stats)
(out/'supplier-check.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
