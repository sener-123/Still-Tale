"""Optional read-only verification against the JLCEDA catalog. Pass --r73 for a quick check."""
from inspect_cli import cli,invoke
from pathlib import Path
import argparse,json,time
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--r73',action='store_true')
    args=parser.parse_args()
    p=Path(__file__).resolve().parent
    reg=json.loads((p/'registry.json').read_text('utf8'))
    cat=json.loads((p/'catalog.json').read_text('utf8'))
    assert len(reg)==52 and set(reg)==set(cat)
    codes=['C482861'] if args.r73 else list(reg)
    sid=cli('open','--headless','--mode','half_offline')['sessionId']
    names={}
    try:
        time.sleep(3)
        for i in range(0,len(codes),5):
            batch=codes[i:i+5]
            result=invoke(sid,"""return await Promise.all(CODES.map(async code=>{
                const r=await eda.lib_Device.getByLcscIds(code), d=Array.isArray(r)?r[0]:r;
                if(!d)throw Error('No result for '+code);
                return [code,d.uuid,d.footprintUuid,d.libraryUuid,d.otherProperty];
            }));""".replace('CODES',json.dumps(batch)),timeout=180)
            assert [row[0] for row in result]==batch
            for code,dev,fp,lib,props in result:
                rec=reg[code]
                assert (dev,fp,lib)==(rec['deviceUuid'],rec['footprintUuid'],rec['libraryUuid']),code
                assert rec['nameSource']==props.get('Name'),code
                assert all(v==props.get(k) for k,v in cat[code].items() if k!='refs'),code
                assert names.setdefault((fp,lib),rec['footprintName'])==rec['footprintName']
                print(code,props['Manufacturer Part'],props['LCSC Part Name'],flush=True)
        for (fp,lib),title in names.items():
            got=invoke(sid,"""const rec=await eda.lib_Footprint.get(...ARGS);
                return [rec?.uuid,rec?.name];""".replace('ARGS',json.dumps([fp,lib])),timeout=180)
            assert got==[fp,title],(fp,title,got)
            print('Verified',title,flush=True)
    finally:
        cli('session','close','--session',sid,'--destroy')
    print('Verified',len(codes),'part numbers and',len(names),'associated library footprints.')
if __name__=='__main__':main()
