"""Optionally recheck an upstream JLCEDA device, symbol and footprint in a separate read-only session."""
from inspect_cli import cli, invoke
from pathlib import Path
import argparse, json, time, zipfile

def records(text):
    for line in text.splitlines():
        if line.strip():
            yield tuple(map(json.loads,line.removesuffix('|').split('||',1)))

def library_body(atoms):
    """Normalize the origin convention when comparing vendor symbols with placed copies."""
    out={}
    hdr3=False
    for h,b in atoms:
        if h['type']=='DOCHEAD' and b.get('uuid')=='28ec716cb96a485887b9d342b47ecf21':
            hdr3=True
        kind=h['type']
        if kind in ('META','DOCHEAD'):continue
        item=b.copy()
        if hdr3 and kind=='ATTR':
            item.setdefault('bold',False)
            item.setdefault('italic',False)
        if hdr3 and kind=='PAD':
            item.setdefault('padLen',0)
        if item.pop('yAxisDirection',None)=='up':
            for k in ('y','dotY1','dotY2','centerY','startY','endY','originY'):
                if item.get(k) is not None:item[k]=-item[k]
            if kind=='POLY' and 'points' in item:
                item['points']=[{**pt,'y':-pt['y']} for pt in item['points']]
        key=(kind,h['id'])
        assert key not in out,key
        out[key]=item
    return out

def compare_doc(expected,actual,description):
    a=library_body(expected); b=library_body(actual)
    assert a and a==b,(description,[k for k in set(a)|set(b) if a.get(k)!=b.get(k)][:8])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--r73',action='store_true',help='check only C482861')
    args=parser.parse_args()
    p=Path(__file__).resolve().parent
    reg=json.loads((p/'registry.json').read_text('utf8'))
    cat=json.loads((p/'catalog.json').read_text('utf8'))
    assert len(reg)==52 and set(reg)==set(cat)
    codes=['C482861'] if args.r73 else list(reg)
    with zipfile.ZipFile(p/'library.zip') as z:
        cache={code:json.loads(z.read(code+'.json')) for code in codes}
    sid=cli('open','--headless','--mode','half_offline')['sessionId']
    checked=set()
    titles={}
    try:
        time.sleep(3)
        for i in range(0,len(codes),3):
            batch=codes[i:i+3]
            result=invoke(sid,"""const known=new Set(KNOWN);
            return await Promise.all(CODES.map(async code=>{
                const r=await eda.lib_Device.getByLcscIds(code), d=Array.isArray(r)?r[0]:r;
                if(!d)throw Error('No result for '+code);
                const s=d.symbolUuid,f=d.footprintUuid,lib=d.libraryUuid;
                const skip=known.has(f+'|'+lib);
                const [symbol,footprint,entry]=await Promise.all([
                    eda.lib_Symbol.getDocumentSource(s,lib),
                    skip?null:eda.lib_Footprint.getDocumentSource(f,lib),
                    skip?null:eda.lib_Footprint.get(f,lib)
                ]);
                return [code,d.uuid,s,f,lib,d.otherProperty,symbol,footprint,entry?.name];
            }));""".replace('CODES',json.dumps(batch)).replace('KNOWN',json.dumps(list(titles))),timeout=180)
            assert [row[0] for row in result]==batch
            for code,dev,sym,fp,lib,props,symbol,footprint,title in result:
                rec=reg[code]
                assert (dev,sym,fp,lib)==(rec['deviceUuid'],rec['symbolUuid'],rec['footprintUuid'],rec['libraryUuid']),code
                assert rec['nameSource']==props.get('Name'),code
                assert props==cache[code]['d']['otherProperty'],code
                assert all(v==props.get(k) for k,v in cat[code].items() if k!='refs'),code
                assert titles.setdefault(fp+'|'+lib,title)==rec['footprintName'],code
                for kind,uid,got in [('symbol',sym,symbol),('footprint',fp,footprint)]:
                    if (kind,uid,lib) in checked:continue
                    assert got and next(records(got))[1]['uuid']==uid,(code,kind)
                    compare_doc(records(cache[code][kind]),records(got),(code,kind))
                    checked.add((kind,uid,lib))
                print(code,props['Manufacturer Part'],props['LCSC Part Name'],rec['footprintName'],flush=True)
    finally:
        cli('session','close','--session',sid,'--destroy')
    print('Verified',len(codes),'part numbers and',len(checked),'associated symbol and footprint documents.')
if __name__=='__main__':main()
