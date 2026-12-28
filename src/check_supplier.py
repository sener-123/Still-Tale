"""Compare local board catalog to both independent JLCEDA netlist exports and the purchase BOM."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,json,re,zipfile
from verify_online import records,compare_doc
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

def verify_sources(paths,netlist):
    """Follow every instance to its embedded library documents and the CLI originals."""
    with zipfile.ZipFile(base/'src/library.zip') as z:
        originals={k:json.loads(z.read(k+'.json')) for k in reg}
    seen=set()
    upstream=defaultdict(set)
    for path in paths:
        docs={}
        metadata={}
        attrs=defaultdict(dict)
        for h,b in records(path.read_text(encoding='utf-8-sig')):
            if h['type']=='DOCHEAD':
                kind=b['docType']
                if kind in ('SYMBOL','DEVICE','FOOTPRINT'):
                    key=(kind,b['uuid'])
                    assert key not in docs,(path,key)
                    docs[key]=[]
            elif kind in ('SYMBOL','DEVICE','FOOTPRINT'):
                docs[key].append((h,b))
                if h['type']=='META':metadata[key]=b
            elif kind in ('SCH_PAGE','PCB') and h['type']=='ATTR' and b.get('parentId'):
                attrs[b['parentId']][b['key']]=b.get('value')
        checked=set()
        for instance in attrs.values():
            if not instance.get('Device'):continue
            ref=instance['Designator']
            assert ref in sku and ref not in seen,(path,ref)
            seen.add(ref)
            code=sku[ref]
            src=originals[code]
            d=src['d']
            props=metadata['DEVICE',instance['Device']]['attributes']
            assert props['Supplier Part']==code,(path,ref)
            for k,v in d['otherProperty'].items():
                if k in ('Symbol','Footprint'):continue
                if k=='3D Model' and v and '|' not in v:v+='|'+d['libraryUuid']
                assert props.get(k)==v,(path,ref,k,props.get(k),v)
                if k=='Designator':continue
                if k=='Name' and path.suffix=='.epcb2' and v.startswith('={') and v.endswith('}'):
                    v=props[v[2:-1]]
                assert netlist[ref].get(k)==v,(path,ref,k,netlist[ref].get(k),v)
            for kind in ('Device','Symbol','Footprint'):
                uid=instance['Device'] if kind=='Device' else props[kind]
                if kind!='Symbol' or path.suffix=='.esch2':
                    assert instance[kind]==netlist[ref][kind]==uid,(path,ref,kind)
                key=(kind.upper(),uid)
                doc=docs[key]
                meta=metadata[key]
                origin=reg[code][kind.lower()+'Uuid']
                assert d['uuid' if kind=='Device' else kind.lower()+'Uuid']==origin,(ref,kind)
                assert d['libraryUuid']==reg[code]['libraryUuid']
                assert meta['source']==origin+'|'+d['libraryUuid'],(path,ref,kind)
                upstream[kind].add(meta['source'])
                if kind!='Device' and key not in checked:
                    compare_doc(records(src[kind.lower()]),doc,(path,ref,kind))
                checked.add(key)
        assert checked==set(docs),(path,set(docs)-checked)
    assert seen==set(sku),set(sku)-seen
    return {k:len(v) for k,v in upstream.items()}

design=base/'StillFrame'
library=verify_sources((design/'sch').rglob('*.esch2'),maps[0])
assert library==verify_sources((design/'pcb').glob('*.epcb2'),maps[1])
assert library=={'Device':52,'Symbol':52,'Footprint':28},library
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
    w.writerow(['立创编号','用量','位号','库器件','厂家','厂家型号','库封装名','器件UUID','库封装UUID','两侧属性','库符号UUID','库UUID','两侧原生符号与封装'])
    for code,v in cat.items():
        z=reg[code]
        w.writerow([code,len(v['refs']),' '.join(v['refs']),z['device'],v['Manufacturer'],v['Manufacturer Part'],z['footprintName'],z['deviceUuid'],z['footprintUuid'],'OK',z['symbolUuid'],z['libraryUuid'],'OK'])
stats=dict(total=len(rows),distinct_lcsc_numbers=len(cat),missing=0,mismatched=0,attribute_warning_groups=len(warnings),affected_references=len(warned),verified_native_documents_per_side=library)
print(stats)
(out/'supplier-check.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
