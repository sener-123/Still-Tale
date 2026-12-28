"""Native JLCEDA Pro library references. The CLI snapshot stores the unedited
documents that back the linked project copies, including their upstream UUIDs."""
from pathlib import Path
from functools import lru_cache
from types import SimpleNamespace
import json,zipfile
from data import parts,registry
base=Path(__file__).resolve().parent
mapping=json.loads((base/'pinmap.json').read_text('utf-8-sig'))
def libnum(ref,oldnum):
    return str(mapping.get(ref,{}).get(str(oldnum),oldnum) or '')
def logical(ref,libnum_):
    return next((k for k in parts[ref]['pins'] if libnum(ref,k)==str(libnum_)),'')
def _remap(ref,field):
    out={}
    for k,v in parts[ref][field].items():
        num=libnum(ref,k)
        if not num:continue
        assert num not in out or out[num]==v,(ref,k,num)
        out[num]=v
    for n,v in mapping.get('_extra',{}).get(ref,{}).items():out[n]=v[0 if field=='pins' else 1]
    return out
def pins(ref):return _remap(ref,'pins')
def names(ref):return _remap(ref,'names')
def js(d):return json.dumps(d,separators=(',',':'),ensure_ascii=False)
def split(s):return tuple(map(json.loads,s.removesuffix('|').split('||',1)))
def line(a,b):return js(a)+'||'+js(b)+'|'
@lru_cache(None)
def record(code):
    with zipfile.ZipFile(base/'library.zip') as z:obj=json.loads(z.read(code+'.json'))
    d=obj['d'];rec=registry[code]
    assert d['otherProperty']['Supplier Part']==code and d['uuid']==rec['deviceUuid']
    assert all(d[k]==rec[k] for k in ('libraryUuid','symbolUuid','footprintUuid'))
    return obj
def source(code,t):return record(code)[t.lower()]
def _key(p):return p['lcsc'] if isinstance(p,dict) else parts[p]['lcsc'] if p in parts else p
def byfp(fp):return next(q for q in parts.values() if q['fp']==fp)
def footpads(fp):
    return [(a['id'],b) for a,b in footprint(byfp(fp)).records if a['type']=='PAD']
def symbol(p):return _doc(_key(p),'symbol')
def footprint(p):return _doc(_key(p),'footprint')
def device(p):return _doc(_key(p),'device')
def attrs(p):return device(p).meta['attributes'].copy()
def ident(doc):return js(dict(name=doc.title,uuid=doc.oid,source=''))
@lru_cache(None)
def placed():
    with zipfile.ZipFile(base/'library.zip') as z:return json.loads(z.read('placed.json'))

@lru_cache(None)
def _doc(code,kind):
    """Use native CLI placements. Local IDs match both exports."""
    d=record(code)['d']
    upstream=d['uuid' if kind=='device' else kind+'Uuid']
    lines=[s for s in placed()[code][kind].splitlines() if s.strip()]
    rows=[split(s) for s in lines]
    head,meta=rows[0][1],rows[1][1]
    assert head['docType']==kind.upper() and meta['source']==upstream+'|'+d['libraryUuid'],code
    if kind=='footprint' and upstream=='28ec716cb96a485887b9d342b47ecf21':
        # J3 predates the 4.1 schema. Preserve the library geometry and UUID.
        # padLen is the optional pin-delay length, unrelated to copper dimensions.
        for i,(a,b) in enumerate(rows):
            if a['type']=='ATTR':
                b.setdefault('bold',False)
                b.setdefault('italic',False)
            elif a['type']=='PAD':
                b.setdefault('padLen',0)
            else:continue
            lines[i]=line(a,b)
    if kind=='device':
        fields=meta['attributes']
        assert fields['Supplier Part']==code
        assert fields['Footprint']==footprint(code).oid and fields['Symbol']==symbol(code).oid
    return SimpleNamespace(oid=head['uuid'],title=meta['title'],meta=meta,records=rows,lines=lines)
