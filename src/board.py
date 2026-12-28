"""Native JLCEDA Pro 4.1 folder-project writer. Dimensions are in mm until serialization."""
from layout import *
from pathlib import Path
import json,sys,time
from functools import lru_cache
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
    def pad(self,id,n,x,y,w,h,dr,plated=True,round_pad=False):
        shape=dict(padType='RECT',width=M(w),height=M(h),radius=0)
        if not plated or round_pad:shape=dict(padType='ELLIPSE',width=M(w),height=M(h))
        self.item('PAD',12 if dr else 1,id,num=n,netName='',centerX=M(x),centerY=M(y),padAngle=0,
            hole=dict(holeType='ROUND',width=M(dr),height=M(dr)) if dr else None,
            defaultPad=shape,specialPad=[],padOffsetX=0,padOffsetY=0,relativeAngle=0,plated=plated,padType='NORMAL',
            topSolderExpansion=M(.034) if plated else 0,bottomSolderExpansion=None,
            topPasteExpansion=None,bottomPasteExpansion=-1000 if dr else None,
            connectMode=None,spokeSpace=None,spokeWidth=None,spokeAngle=None,padLen=0)
    def line(self,a,b,w=.15,l=3):
        assert l in (3,4)
        return self.item('POLY',l,netName='',width=M(w),path=[M(a[0]),M(a[1]),'L',M(b[0]),M(b[1])],polyType='NORMAL')
    def label(self,x,y,value,h=.8,angle=0,l=3):
        self.item('STRING',l,x=M(x),y=M(y),text=value,**font(h,angle,l==4))
def font(h=.8,a=0,mirror=False):
    return dict(fontFamily='default',fontSize=M(h),strokeWidth=M(max(.13,h*.15)),bold=False,italic=False,origin='CENTER_MIDDLE',angle=a,reverse=False,expansion=0,mirror=mirror,specialColor=None)
def fp_id(index):return 'e'+str(index+1)
def attr(d,oid,parent,key,val,pt=None,h=.8,l=3):
    x,y=(M(pt[0]),M(pt[1])) if pt else (None,None)
    d.item('ATTR',l,oid,parentId=parent,x=x,y=y,key=key,value=val,keyVisible=False,valueVisible=bool(pt),**font(h))
def pattern_note(fp):
    return {'FPC6':'Pin 1 on left viewed as attached panel. Custom CTP numbering. Keep local lands.',
            'FPC40':'Pin 1 on left viewed as attached panel. Custom panel numbering and tabs.',
            'SH2':'Speaker 1 positive, 2 negative. Keep mounting tabs.',
            'R0603':'Hand solder. Pads 0.975 x 0.95 mm.',
            'C0603':'Hand solder. Pads 1.075 x 0.95 mm.',
            'QFN88':'Pin 89 grounded. Local exposed copper 6.70 x 6.70 mm.'}.get(fp,'Local drawing, retain pad numbering and orientation.')
@lru_cache(None)
def footprint_lines(fp):
    d=Doc('FOOTPRINT','fp:'+fp,pattern_title(fp),description='StillFrame local pattern '+fp+' / '+pattern_note(fp),tags=['StillFrame',fp])
    for typ,key,k in stack:
        if typ=='CANVAS' or typ=='ACTIVE_LAYER' or (typ=='LAYER' and json.loads(key)[1] in [1,2,3,4,5,6,7,8,9,10,11,12,47,48,49,50]): d.add(typ,key,**k)
    if fp=='TYPEC31':light.usb_pads(d)
    else:
        for i,row in enumerate(lands(fp)):d.pad(fp_id(i),*row)
    for mod in modules:mod.silk(d,fp)
    if fp=='QFN88':
        for u in [-1,1]:
            for v in [-1,1]:
                d.line((u*4.65,v*5.1),(u*5.1,v*5.1))
                d.line((u*5.1,v*5.1),(u*5.1,v*4.65))
        d.line((-5.5,4.9),(-5.5,5.12),.32)
    if fp=='SOT23-5':
        for y in [-1.6,1.6]:d.line((-.8,y),(.8,y))
        d.line((-1.4,1.68),(-1.15,1.68),.28)
    if fp=='LED0603':d.line((-1.53,-.59),(-1.53,.59),.2)
    if fp=='X3225':d.line((-1.55,-1.67),(-.95,-1.67),.19)
    if fp=='TF01A':
        for i,x in enumerate((-4.95,3.05)):d.pad('e'+str(900+i),'',x,-5.70,1.,1.,1.,False)
        for x in [-7.4,7.4]:d.line((x,-3.85),(x,3.05),.15)
        d.line((-7.4,-8.85),(7.4,-8.85),.15)
        d.line((2.08,6.48),(2.42,6.48),.22)
        d.label(-.95,-1.7,'TF',1.35)
        d.line((-.95,-7.6),(-.95,-5.8),.2)
        for sgn in (-1,1):d.line((-.95,-5.8),(-.95+sgn*.65,-6.45),.2)
    if fp=='SOT23':
        d.line((.88,-.30),(.88,.30))
        d.line((1,-1.74),(1.35,-1.74),.23)
    if fp=='SW-SMD':
        for y in [-1.65,1.65]:d.line((-2,y),(2,y))
        for x in [-.9,.9]:d.line((x,-.75),(x,.75))
        for y in [-.75,.75]:d.line((-.9,y),(.9,y))
    if fp in ('FPC40','FPC6'):
        n=int(fp[3:])
        h=.25*n+2.85
        front=4.14 if n==40 else 3.54
        d.line((-h,front),(h,front),.16)
        d.line((-h,3.0),(-h,front),.16);d.line((h,3.0),(h,front),.16)
        for x in (-1,1):
            d.line((x*(h-.05),-1.1),(x*(h-.05),-1.65))
            d.line((x*(h-.05),-1.65),(x*(h-1.7),-1.65))
        m=-.25*(n-1)
        d.line((m-.16,-2.80),(m+.16,-2.80),.26)
        d.label(0,1.97,'LCD 40' if n==40 else 'CTP 6',.85)
    if fp.startswith('HDR'):
        n=int(fp[-1]);w=1.27*n
        for y in (-1.27,1.27):d.line((-w,y),(w,y))
        for x in (-w,w,2.54-w):d.line((x,-1.27),(x,1.27))
    attr(d,'e501','','Footprint',pattern_title(fp))
    attr(d,'e502','','Designator','REF**')
    return d.lines
def silk(d):
    for mod in modules:mod.silk(d,'BOARD')
    for x,y,t,h in [(18,8.6,'STILLFRAME',2.1),(18,5.6,'F1C200S   /   REV F',1.08),
        (68,61.35,'RESET',.87),(62,18.25,'J2  SD',.92),
        (36.4,6.85,'J3   DEBUG',.84),(99,1.6,'RUN',.73),
        (19.8,38.7,'CORE   1V1',.83),(17.9,14.65,'I/O  3V20',.83),
        (30.8,11.65,'DDR   2V5',.82),(27,42.85,'AV   2V8',.82),
        (32.11,56.7,'J4    40P   TOP',.95),(32.11,54.85,'LCD1=K   2=A   /   0.50',.76),
        (94.84,57.0,'J5  6P  BOTTOM',.85),(94.84,55.37,'TP1=RST    2=VCC',.76),
        (50.8,48.3,'5.0   LCD',1.67),(50.8,45.1,'800 x 480    /    GT911',.93),
        (87.5,27.4,'MONO   /   8R   2W',.89),
        (80.25,63.8,'STILLFRAME',1.18),(80.25,61.0,'EP5006S-DCT',.87)]:
        d.label(x,y,t,h)
    for i,val in enumerate(['G','TX','RX']):d.label(pads['J3.'+str(i+1)][0],4.6,val,.74)
    for x in (7.75,28.25):d.line((x,3.6),(x,10.9),.2)
    for y in (3.6,10.9):d.line((7.75,y),(28.25,y),.2)
    d.line((39.65,51),(61.95,51),.18)
    d.line((69.65,31.05),(98.5,31.05),.16)
    d.label(56,39,'STILLFRAME    /    F',2.2,l=4)
    d.label(56,34,'5 INCH    +    CAPACITIVE TOUCH',1.14,l=4)
    d.label(56,30,'F1C200S     /     5 V DC',1.14,l=4)
def board_lines():
    import schematic as sch
    channels=json.loads((root/'src/channels.json').read_text())
    syms={};devs={};fps={}
    for ref,p in parts.items():
        syms[p['kind']]=sch.symbol(p).lines
        devs[p['value']]=sch.device(p).lines
        fps[p['fp']]=footprint_lines(p['fp'])
    output=[]
    for group in (syms,fps,devs):
        for lines in group.values():output.extend(lines)
    d=Doc('PCB','pcb','StillFrame F',board=uid('board'),parent='',zIndex=None)
    for typ,key,k in stack:d.add(typ,key,**k)
    d.item('POLY',11,netName='',width=4,path=['R',0,M(H),M(W),M(H),0,0],polyType='BOARD_OUTLINE')
    for i,(x,y) in enumerate(holes):d.pad(uid('mh'+str(i)),'',x,y,2.7,2.7,2.7,False)
    for n in ['']+sorted(nets):
        d.add('NET',['NET',n],netType=None,specialColor=None,retLine=True,differentialName=None,isPositiveNet=False,equalLengthGroupName=None)
    names={'U1':(31.2,26.7),'U2':(13.6,34.6),'U3':(13.6,24.5),'U4':(30.8,17.38),'U5':(31.9,39.25),
           'SW1':(68,67.0),'Y1':(48.25,21.65),'D1':(101.5,3.5),
           'R3':(23.55,23.45),'R4':(17.2,26.55),'R73':(20.90,58.05),
           'R19':(30.65,21.10),
           'C35':(51.1,23.50),'C36':(53.1,26.10),'R10':(49.6,28.65)}
    for ref,p in parts.items():
        x,y,ang=place[ref];oid=uid('comp:'+ref);fp=p['fp'];dev=uid('dev:'+p['value'])
        info={}
        for i,(num,*_) in enumerate(lands(fp)):
            pid=fp_id(i)
            d.add('PAD_NET',['PAD_NET',oid,num,pid],partitionId='',padNet=p['pins'][num],padLen=None,propagationDelay=None,attrsMap={})
            info[oid+pid]=dict(pinClass='',differentialPairClass='')
        attrs={'Reuse Block':'','Group ID':'','Channel ID':channels.get(ref,''),'Unique ID':uid('id:'+ref),'DeviceName':sch.identify(p['value'],dev)}
        d.item('COMPONENT',1,oid,x=M(x),y=M(y),angle=ang,attrs=attrs,pinSwap=False,pinSwapInfo=info,footprintPrimitives=True)
        attr(d,oid+'e501',oid,'Footprint',uid('fp:'+fp))
        attr(d,oid+'e502',oid,'Designator',ref,names.get(ref),.74)
        attr(d,oid+'e0',oid,'Device',dev)
        attr(d,oid+'e600',oid,'Assembly Label',p['value'])
        for k,(key,val) in enumerate(purchase(p).items(),601):attr(d,oid+'e'+str(k),oid,key,val)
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
    (out/(out.name+'.eprj3')).write_text(json.dumps(cfg,indent=2,ensure_ascii=False),encoding='utf8')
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




