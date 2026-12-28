"""Native JLCEDA Pro 4.1 folder-project writer. Dimensions are in mm until serialization."""
from layout import *
from pathlib import Path
import json,sys,time
import vendor, zipfile
root=Path(__file__).resolve().parents[1]
stack=json.loads((root/'src/stack.json').read_text(encoding='utf8'))
stamp=1798387038000
def M(v):return round(v/.0254,5)
def js(d):return json.dumps(d,separators=(',',':'),ensure_ascii=False)
def dump(file,lines):
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_text('\n'.join(lines)+'\n',encoding='utf8',newline='\n')
class Doc:
    def __init__(self,kind,key,title,**meta):
        self.id=uid(key)
        self.lines=[js(dict(type='DOCHEAD'))+'||'+js(dict(docType=kind,client=uid('writer'),uuid=self.id,updateTime=stamp,version=str(stamp),editVersion='2.3.0',user={}))+'|']
        self.add('META','META',title=title,source='',**meta)
    def add(self,typ,id=None,**kw):
        i=len(self.lines)
        if id is None:id=uid(self.id+str(i))
        if isinstance(id,list):id=js(id)
        self.lines.append(js(dict(type=typ,ticket=i,id=id))+'||'+js(kw)+'|')
        return id
    def item(self,typ,layer,id=None,**kw):
        return self.add(typ,id,groupId=0,layerId=layer,locked=False,zIndex=len(self.lines),**kw)
    def mounting_hole(self,id,x,y):
        # The only standalone pads on this board are the four chassis holes.
        diameter=M(2.7)
        shape=dict(padType='ELLIPSE',width=diameter,height=diameter)
        self.item('PAD',12,id,num='',netName='',centerX=M(x),centerY=M(y),padAngle=0,
            hole=dict(holeType='ROUND',width=diameter,height=diameter),
            defaultPad=shape,specialPad=[],padOffsetX=0,padOffsetY=0,relativeAngle=0,plated=False,padType='NORMAL',
            topSolderExpansion=0,bottomSolderExpansion=None,topPasteExpansion=None,bottomPasteExpansion=-1000,
            connectMode=None,spokeSpace=None,spokeWidth=None,spokeAngle=None,padLen=0)
    def line(self,a,b,w=.15,l=3):
        assert l in (3,4)
        return self.item('POLY',l,netName='',width=M(w),path=[M(a[0]),M(a[1]),'L',M(b[0]),M(b[1])],polyType='NORMAL')
    def label(self,x,y,value,h=.8,angle=0,l=3):
        self.item('STRING',l,x=M(x),y=M(y),text=value,**font(h,angle,l==4))
def font(h=.8,a=0,mirror=False):
    return dict(fontFamily='default',fontSize=M(h),strokeWidth=M(max(.13,h*.15)),bold=False,italic=False,origin='CENTER_MIDDLE',angle=a,reverse=False,expansion=0,mirror=mirror,specialColor=None)
def attr(d,oid,parent,key,val,pt=None,h=.8,l=3):
    x,y=(M(pt[0]),M(pt[1])) if pt else (None,None)
    d.item('ATTR',l,oid,parentId=parent,x=x,y=y,key=key,value=val,keyVisible=False,valueVisible=bool(pt),**font(h))
def silk(d):
    for mod in modules:mod.board_silk(d)
    for x,y,t,h in [(18,8.6,'STILLTALE',2.1),(18,5.6,'F1C200S   /   REV F',1.08),
        (68,61.35,'RESET',.87),(62,18.25,'J2  SD',.92),
        (36.4,6.85,'J3   DEBUG',.84),(99,1.6,'RUN',.73),
        (19.8,38.7,'CORE   1V1',.83),(17.9,14.65,'I/O  3V20',.83),
        (30.8,11.65,'DDR   2V5',.82),(27,42.85,'AV   2V8',.82),
        (32.11,56.7,'J4    40P   TOP',.95),(32.11,54.85,'LCD1=K   2=A   /   0.50',.76),
        (94.84,56.7,'J5  6P  BOTTOM',.85),(94.84,55.15,'6=RST   1=SCL',.76),
        (50.8,48.3,'5.0   LCD',1.67),(50.8,45.1,'800 x 480    /    GT911',.93),
        (87.5,27.4,'MONO   /   8R   2W',.89),
        (80.25,63.8,'STILLFRAME',1.18),(80.25,61.0,'EP5006S-DCT',.87)]:
        d.label(x,y,t,h)
    for i,val in enumerate(['G','TX','RX']):d.label(pads['J3.'+str(i+1)][0],4.6,val,.74)
    for x in (7.75,28.25):d.line((x,3.6),(x,10.9),.2)
    for y in (3.6,10.9):d.line((7.75,y),(28.25,y),.2)
    d.line((39.65,51),(61.95,51),.18)
    d.line((69.65,31.05),(98.5,31.05),.16)
    d.label(56,39,'STILLTALE    /    F',2.2,l=4)
    d.label(56,34,'5 INCH    +    CAPACITIVE TOUCH',1.14,l=4)
    d.label(56,30,'F1C200S     /     5 V DC',1.14,l=4)
def board_lines():
    channels=json.loads((root/'src/channels.json').read_text())
    with zipfile.ZipFile(root/'src/library.zip') as z:
        placed=json.loads(z.read('pcb.json'))
    assert set(placed)==set(parts)
    output=[]
    for get in (vendor.symbol,vendor.footprint,vendor.device):
        docs={get(ref).oid:get(ref) for ref in parts}
        for doc in docs.values():output.extend(doc.lines)
    d=Doc('PCB','pcb','StillFrame F',board=uid('board'),parent='',zIndex=None)
    for typ,key,k in stack:d.add(typ,key,**k)
    d.item('POLY',11,netName='',width=4,path=['R',0,M(H),M(W),M(H),0,0],polyType='BOARD_OUTLINE')
    for i,(x,y) in enumerate(holes):d.mounting_hole(uid('mh'+str(i)),x,y)
    for n in ['']+sorted(nets):
        d.add('NET',['NET',n],netType=None,specialColor=None,retLine=True,differentialName=None,isPositiveNet=False,equalLengthGroupName=None)
    names={'U1':(31.2,26.7),'U2':(13.6,34.6),'U3':(13.6,24.5),'U4':(30.8,17.38),'U5':(31.9,39.25),
           'SW1':(68,67.0),'Y1':(48.25,21.65),'D1':(101.5,3.5),
           'R3':(23.55,23.45),'R4':(18.4,26.75),'R73':(20.90,58.05),
           'R19':(30.65,21.10),
           'C35':(51.1,23.50),'C36':(54.2,26.10),'R10':(49.6,28.65)}
    for ref,p in parts.items():
        x,y,ang=place[ref]
        dev,fp=vendor.device(ref),vendor.footprint(ref)
        item=placed[ref]
        assert item['code']==p['lcsc']
        oid=item['id']
        fields=item['fields'].copy()
        pins=vendor.pins(ref)
        info={}
        for pid,pad in vendor.footpads(p['fp']):
            num=str(pad['num'])
            d.add('PAD_NET',['PAD_NET',oid,num,pid],partitionId='',padNet=pins[num],padLen=None,propagationDelay=None,attrsMap={})
            info[oid+pid]=dict(pinClass='',differentialPairClass='')
        attrs={'Reuse Block':'','Group ID':'','Channel ID':channels[ref],'Unique ID':uid('id:'+ref),'DeviceName':vendor.ident(dev)}
        assert fields['pinSwapInfo']==info,ref
        fields.update(x=M(x),y=M(y),angle=ang,attrs=attrs,pinSwap=False,pinSwapInfo=info,footprintPrimitives=True)
        assert fields['layerId']==1
        d.add('COMPONENT',oid,**fields)
        tags={b['key']:a['id'] for a,b in fp.records if a['type']=='ATTR' and not b.get('parentId')}
        attr(d,oid+tags.get('Footprint','ee0'),oid,'Footprint',fp.oid)
        attr(d,oid+tags['Designator'],oid,'Designator',ref,names.get(ref),.74)
        attr(d,oid+'e0',oid,'Device',dev.oid)
        attr(d,oid+'e600',oid,'Assembly Label',p['value'])
    silk(d)
    return output+d.lines
def project(out,pages):
    dic={}
    owner='0'*32
    b=uid('board');s=uid('sch');pc=uid('pcb')
    common=dict(source='',version=str(stamp),updateTime=stamp)
    profile=dict(boards={b:dict(uuid=b,title='StillFrame F',zIndex=1)},
       schematics={s:dict(uuid=s,name='StillFrame',board=b,**common)},
       sheets={uid('page:'+t):dict(uuid=uid('page:'+t),title=t,schematic_uuid=s,zIndex=i,**common) for i,t in enumerate(pages,1)},
       pcbs={pc:dict(uuid=pc,title='StillFrame F',board=b,parent_uuid='',**common)},panels={},blockSymbols={},owner=dict(uuid=owner),simSchematics={},simulations={})
    date='2026-12-27 23:57:18'
    cfg=dict(name=out.name,owner_uuid=owner,creator_uuid=owner,created_at=date,updated_at=date,modifier_uuid=owner,content='StillFrame F 5in picture frame / placement only',archive=False,cbb_project=0,thumb='',ticket=1,g_ticket=1,boards=[],block_symbol_attrs_groups={},default_sheet=uid('page:'+pages[0]),branch_uuid='',pcb_count=1,format='folder',profile=profile)
    target=out/(out.name+'.eprj3')
    if not target.exists():target.write_text(json.dumps(cfg,indent=2,ensure_ascii=False),encoding='utf8')
    else:
        existing=json.loads(target.read_text('utf-8-sig'))['profile']
        for group in ('boards','schematics','sheets','pcbs'):assert set(existing[group])==set(profile[group]),group
        if (out/'sch/StillFrame/StillFrame.ecfg').exists():return
    d=Doc('SCH','sch','StillFrame',board=b,zIndex=None)
    for typ,key,k in stack:
        if typ=='RULE' and 'TRACK' in key:
            v=k['ruleContext']['track']['content'][0]
            d.add(typ,key,ruleState=k['ruleState'],ruleContext=dict(unit='mm',track=dict(isOpen=True,content=[dict(layerId=1,**{t:round(v[t]*.0254,5) for t in ['stroMin','stroMax','stroDef']})])))
    dump(out/'sch/StillFrame/StillFrame.ecfg',d.lines)
def build(out):
    import schematic
    out.mkdir(exist_ok=True,parents=True)
    pages=schematic.build(out)
    project(out,pages)
    dump(out/'pcb/StillFrame F.epcb2',board_lines())
if __name__=='__main__':build(Path(sys.argv[1]) if len(sys.argv)>1 else root/'StillFrame')




