"""StillFrame native JLCEDA Pro schematic. Layout units are 10 mil, y increases downwards here."""
from pathlib import Path
from collections import defaultdict
import json, re
from data import parts, uid, modules, rgbpins, purchase, pattern_title, registry

INK, MUTED, ACCENT, BORDER = '#19334A', '#41576B', '#00665E', '#8FA9AD'
RED, TRACE, NET, SYMBOL = '#8F3C25', '#196048', '#0B4C89', '#69352B'
STAMP = 1798387038000
PAGE_NAMES = ['01 Core','02 Power','03 Interfaces','04 Display','05 Controls','06 Audio','07 Input']
def dump(v):
    return json.dumps(v,ensure_ascii=False,separators=(',',':'))

def identify(name,id):
    return dump(dict(uuid=id,name=name,source=''))

def font(size=10,align='LEFT_MIDDLE',color=INK,bold=False):
    return dict(fontSize=size,fontFamily='Arial',fontWeight=bold,italic=False,
        underline=False,strikeout=False,align=align,color=color,fillColor=None,rotation=0)

def pen(color,width,fill=''):
    return dict(strokeColor=color,strokeWidth=width,strokeStyle='SOLID',
                fillColor=fill,fillStyle='NONE' if not fill else 'SOLID')

class Doc:
    """A native document with local UUIDs and an increasing logical ticket per atom."""
    def __init__(self,typ,docid,**meta):
        self.oid=docid
        self.part=None
        head=dict(docType=typ,uuid=docid,client=uid('StillFrame.sch'),updateTime=STAMP,
                  version=str(STAMP),editVersion='2.3.0',user={})
        self.lines=['{"type":"DOCHEAD"}||'+dump(head)+'|']
        self.put('META','META',source='',**meta)
        if typ!='DEVICE':
            self.put('CANVAS','CANVAS',originX=0,originY=0)
        if typ=='SYMBOL':
            self.part=self.put('PART',uid('unit:'+docid),title='')
    def put(self,typ,oid=None,**fields):
        n=len(self.lines)
        oid=oid or uid(self.oid+'/'+str(n))
        if typ not in ['META','PART','CANVAS']:
            if self.part:
                fields['partId']=self.part
            if typ not in ['LINE']:
                fields.update(zIndex=n,locked=False)
            if typ!='WIRE':
                fields['yAxisDirection']='up'
                for k in ['y','startY','endY','dotY1','dotY2','centerY']:
                    if fields.get(k) is not None:
                        fields[k]=-fields[k]
                for pt in fields.get('points',[]):
                    pt['y']=-pt['y']
        self.lines.append(dump(dict(type=typ,ticket=n,id=oid))+'||'+dump(fields)+'|')
        return oid
    def attr(self,parent,key,val,x=None,y=None,align='LEFT_MIDDLE',size=10,color=INK,bold=False):
        return self.put('ATTR',parentId=parent,key=key,value=val,x=x,y=y,
            keyVisible=False,valueVisible=x is not None,**font(size,align,color,bold))
    def text(self,x,y,value,size=11,color=INK,bold=False,a='LEFT_MIDDLE'):
        self.put('TEXT',x=x,y=y,value=value,**font(size,a,color,bold))
    def box(self,x,y,x2,y2,color=BORDER,width=.7,fill=''):
        self.put('RECT',dotX1=x,dotY1=y,dotX2=x2,dotY2=y2,radiusX=0,radiusY=0,
                 rotation=0,**pen(color,width,fill))
    def poly(self,*pts,color=SYMBOL,width=1.25,closed=False):
        self.put('POLY',points=[dict(x=x,y=y) for x,y in pts],closed=closed,
                 startShape=None,endShape=None,**pen(color,width))
    def dot(self,x,y,r=1.7):
        self.put('CIRCLE',centerX=x,centerY=y,radius=r,**pen(SYMBOL,1.0))

class Symbol(Doc):
    def __init__(self,p):
        super().__init__('SYMBOL',uid('sym:'+p['kind']),title=p['kind'],
                         description='',tags=['StillFrame'],docType=2)
        self.p=p
        self.pads={}
        self.nc={}
        self.attr(self.part,'Symbol',self.oid)
        self.attr(self.part,'Name',p['kind'])
        self.attr(self.part,'Designator',re.sub(r'\d+$','?',p['ref']))
    def pin(self,num,x,y,length=20,angle=0,etype='Passive',visible=True,name=None):
        num=str(num)
        name=name or self.p['names'].get(num,num)
        assert num in self.p['pins'] and num not in self.pads, (self.p['ref'],num)
        self.pads[num]=(x,y)
        parent=self.put('PIN',display=True,x=x,y=y,length=length,rotation=angle,
                        color=SYMBOL,pinShape='NONE')
        self.nc[num]=parent
        if visible:
            d=1 if angle==0 else -1
            self.attr(parent,'Pin Name',name,x+d*(length+5),y,
                      'LEFT_MIDDLE' if d>0 else 'RIGHT_MIDDLE',10,INK)
            self.attr(parent,'Pin Number',num,x+d*length/2,y-6,'CENTER_MIDDLE',8.5,RED)
        else:
            self.attr(parent,'Pin Name',name)
            self.attr(parent,'Pin Number',num)
        self.attr(parent,'Pin Type',etype)
        if not self.p['pins'][num]:
            self.attr(parent,'NO_CONNECT','yes')
    def standard(self,code):
        """IEC-style passives. Terminal 1 at left except for LEDs with K at right."""
        if code=='C':
            self.poly((-3,-9),(-3,9),width=2)
            self.poly((3,-9),(3,9),width=2)
            h=3
        elif code=='L':
            for x in (-12,-6,0,6):
                self.poly((x,0),(x+.5,-3),(x+1.75,-5),(x+4.25,-5),(x+5.5,-3),(x+6,0))
            h=12
        elif code in ['SW','K']:
            self.dot(-10,0);self.dot(10,0)
            self.poly((-10,-5),(10,-5));self.poly((0,-5),(0,-11))
            self.poly((-4,-11),(4,-11))
            h=12
        elif code in ['LED','D']:
            self.poly((-7,-7),(-7,7),(7,0),(-7,-7))
            self.poly((7,-7),(7,7),width=1.75)
            for x in ((-4,3) if code=='LED' else ()):
                self.poly((x,-8),(x+5,-13),(x+5,-10))
                self.poly((x+5,-13),(x+2,-13))
            h=7
        else:
            self.box(-11,-4,11,4,SYMBOL,1.25)
            h=11
        nums=list(self.p['pins'])
        if code in ['LED','D'] and self.p['names'].get(nums[0],'').upper() in ['K','C','CATHODE','-']:
            nums.reverse()
        for n,dx in zip(nums,[-1,1]):
            self.pin(n,dx*20,0,length=20-h,angle=0 if dx<0 else 180,visible=False)
    def block(self,width,height,left,right):
        self.box(-width//2,-height//2,width//2,height//2,SYMBOL,1.3)
        for d,group in [(-1,left),(1,right)]:
            for item in group:
                self.pin(item[0],d*(width//2+20),item[1],20,0 if d<0 else 180,
                         etype=item[2] if len(item)>2 else 'Passive',
                         name=item[3] if len(item)>3 else None)

def display_source(p):
    # Default library field. Detailed local labels carry voltage/precision and function.
    return registry[p['lcsc']]['nameSource']

def device(p):
    sym=uid('sym:'+p['kind'])
    fp=uid('fp:'+p['fp'])
    fields={'Symbol':sym,'Footprint':fp,'Designator':re.sub(r'\d+$','?',p['ref']),
            'Assembly Label':p['value'],'Name':display_source(p),'Convert to PCB':'yes','Add into BOM':'yes',
            'SymbolName':identify(p['kind'],sym),'FootprintName':identify(pattern_title(p['fp']),fp)}
    fields.update(purchase(p))
    return Doc('DEVICE',uid('dev:'+p['value']),title=p['value'],attributes=fields,
               tags=['StillFrame'],images=[])

def library(ref):
    p=parts[ref]
    return symbol(p).lines+device(p).lines

class Sheet(Doc):
    def __init__(self,n,title,subtitle):
        self.name=PAGE_NAMES[n-1]
        super().__init__('SCH_PAGE',uid('page:'+self.name),title=self.name,
                         schematic=uid('sch'),zIndex=n)
        self.refs=[]
        self.channel_tags={}
        self.positions={}
        self.edges=defaultdict(list)
        # A3 landscape, 1600 x 1120 design units, with a narrow print margin.
        self.box(0,0,1600,1120,INK,1.5)
        self.poly((0,76),(1600,76),color=INK,width=1.4)
        self.poly((0,1060),(1600,1060),color=INK,width=1.25)
        self.poly((205,0),(205,76),color=INK,width=1.25)
        self.text(26,28,'StillFrame',24,INK,True)
        self.text(27,54,'F1C200S   /   64 MB DDR',10,ACCENT,True)
        self.text(235,28,title,21,INK,True)
        self.text(236,55,subtitle,11.5,MUTED)
        self.text(1568,38,'%02d   /   07'%n,21,ACCENT,True,'RIGHT_MIDDLE')
        self.text(26,1090,'STILLFRAME   /   F',13,INK,True)
        for i,item in enumerate(['主控','供电','存储与调试','屏幕与触控','时钟与按键','音频','背光与 USB'],1):
            self.text(227+(i-1)*155,1090,'0%d   %s'%(i,item),13,
                      ACCENT if i==n else MUTED,i==n)
        self.text(1572,1090,'布局版     ·     A3     /     JLCEDA PRO',12,MUTED,False,'RIGHT_MIDDLE')
    def section(self,x,y,w,name):
        self.text(x,y,name,15,ACCENT,True)
        self.poly((x,y+17),(x+w,y+17),color=BORDER,width=.85)
    def place(self,ref,x,y,angle=0,tag=None):
        p=parts[ref]
        s=symbol(p)
        sid=s.oid
        fid=uid('fp:'+p['fp'])
        did=uid('dev:'+p['value'])
        attrs=dict(DeviceName=identify(p['value'],did),SymbolName=identify(p['kind'],sid),
            FootprintName=identify(pattern_title(p['fp']),fid),Symbols='[]',Devices='[]',Footprints='[]')
        assert ref not in self.refs
        self.refs.append(ref)
        comp=self.put('COMPONENT',partId=s.part,x=x,y=y,rotation=angle,isMirror=False,attrs=attrs)
        # JLCEDA retains an alphabetic prefix on a numeric instance ID. All
        # other instance IDs use the default I marker. Compare to sch_Netlist.
        prefix=re.fullmatch(r'([a-zA-Z]+)[0-9]+',comp)
        self.channel_tags[ref]=prefix.group(1) if prefix else 'I'
        for key,val in [('Device',did),('Symbol',sid),('Footprint',fid),('Unique ID',uid('id:'+ref)),
                        ('Add into BOM','yes'),('Convert to PCB','yes')]:
            self.attr(comp,key,val)
        for key,v in purchase(p).items():self.attr(comp,key,v)
        if tag is None:
            tag=(x+14,y-7,'LEFT_MIDDLE') if angle in [90,270] else (x,y-30,'CENTER_MIDDLE')
        tx,ty,align=tag
        self.attr(comp,'Designator',ref,tx,ty,align,11,INK,True)
        verbose = p['kind'] not in ('C','R') or ref in ('R3','R4','C72')
        position=(tx,ty+14,align,10.5,MUTED)
        self.attr(comp,'Name',display_source(p),*(() if verbose else position))
        self.attr(comp,'Assembly Label',p['value'],*(position if verbose else ()))
        pinmap={}
        for num,(px,py) in s.pads.items():
            for _ in range(angle//90):
                px,py=py,-px
            pt=(px+x,py+y)
            pinmap[num]=pt
            self.positions[(ref,num)]=(pt,p['pins'][num])
        return pinmap
    def wire(self,net,*paths,label=None):
        assert net
        group=self.put('WIRE')
        for path in paths:
            for a,b in zip(path,path[1:]):
                assert a[0]==b[0] or a[1]==b[1],(net,a,b)
                if a==b: continue
                self.edges[net].append((a,b))
                self.put('LINE',lineGroup=group,startX=a[0],startY=a[1],endX=b[0],endY=b[1],
                         **pen(TRACE,1.05))
        if label is None:
            self.attr(group,'NET',net)
        else:
            self.attr(group,'NET',net,*label,10.5,NET,True)
    def flag(self,net,x,y,dx=0,dy=0):
        px,py=x+dx,y+dy
        if dx:
            self.wire(net,[(x,y),(px,py)],label=(px,py-2,'LEFT_BOTTOM' if dx<0 else 'RIGHT_BOTTOM'))
        else:
            self.wire(net,[(x,y),(px,py)],label=(px,py+(-2 if dy<0 else 2),
                        'CENTER_BOTTOM' if dy<0 else 'CENTER_TOP'))
    def save(self,folder):
        from board import footprint_lines
        syms,devs,fps={},{},{}
        for ref in self.refs:
            p=parts[ref]
            syms[p['kind']]=symbol(p).lines
            devs[p['value']]=device(p).lines
            if p['fp'] not in fps:
                fps[p['fp']]=footprint_lines(p['fp'])
        output=[]
        for group in [syms,fps,devs]:
            for lines in group.values(): output.extend(lines)
        output.extend(self.lines)
        folder.mkdir(parents=True,exist_ok=True)
        (folder/(self.name+'.esch2')).write_text('\n'.join(output)+'\n',encoding='utf-8',newline='\n')


# U1 keeps the physical pad numbers while grouping rails and alternate functions.
LEFT=[[5,20,50,67,73],[22,35,71],[30,31,32,34,36,33],[80,4,81,83,75,76],
      [51,52,70],[74,82,89],[1,2,3,72,77,78,79,84,85,86,87,88],[68,69],[63,64,65,66]]
RIGHT=[[53,54,55,56,57,58],list(range(37,50)),[59,60,61,62],rgbpins]
FUNC={37:'PE12 / SDA',38:'PE11 / SCL',39:'PE10 / INT',40:'PE9 / AMP',41:'PE8 / RX2',42:'PE7 / TX2',43:'PE6 / PWM1',
      48:'PE1 / TX0',49:'PE0 / RX0',53:'PF5 / D2',54:'PF4 / D3',55:'PF3 / CMD',56:'PF2 / CLK',57:'PF1 / D0',58:'PF0 / D1',
      59:'PC0 / LED',61:'PC2 / RST',62:'PC3 / DISP'}
for idx,num in enumerate(rgbpins):
    FUNC[num]='PD%d / '%idx+(['D'+str(i) for i in (*range(2,8),*range(10,16),*range(18,24))]+['CLK','DE','HS','VS'])[idx]
def soc_side(groups):
    y=-410
    rows=[]
    for g in groups:
        for k in g:
            t='BI'
            if k in [5,20,22,30,31,32,34,35,36,50,67,71,73,80]:t='Power'
            if k in [74,82,89]:t='Ground'
            if k in [2,33,41,44,45,46,47,49,51,70,77,78,79,84,85,86,87]:t='IN'
            if k in [1,3,4,40,42,43,48,52,56,59,61,62,72,75,76,81,83,88]+rgbpins:t='OUT'
            rows.append((k,y,t,FUNC.get(k)))
            y+=15
        y+=20 if groups is LEFT else 40
    return rows

def symbol(p):
    s=Symbol(p)
    code=p['kind']
    if code=='SOC':
        s.block(230,860,soc_side(LEFT),soc_side(RIGHT))

    elif code=='BUCK':
        s.block(110,130,[(4,-40,'Power'),(1,0,'IN'),(2,40,'Ground')],
                [(3,-40,'OUT'),(5,40,'IN')])
    elif code=='LDO':
        s.block(110,130,[(1,-40,'Power'),(3,0,'IN'),(2,40,'Ground')],
                [(5,-40,'OUT'),(4,40,'Passive')])
    elif code=='POWER':
        s.block(90,100,[],[(1,-25),(2,25)])
    elif code=='SD':
        s.block(220,340,[(str(n),y) for n,y in [(1,-80),(2,-40),(3,0),(5,40),(7,80),(8,120)]],
              [(4,-120),(9,-70),(6,-10),(10,25),(11,60),(12,95),(13,130)])
    elif code=='UART':
        s.block(130,200,[(2,-30),(3,30)],[(1,60)])
    elif code=='PANEL':
        s.block(170,800,[(k,-360+(k-5)*30+(k-5)//8*15) for k in range(5,29)],
                [(n,-360+40*i) for i,n in enumerate([1,2,3,4,*range(29,43)])])
    elif code=='TOUCH':
        s.block(140,310,[(n,y) for n,y in [(6,-90),(5,-30),(1,30),(4,90)]],
                [(2,-100),(3,-25),(7,45),(8,105)])
    elif any(m.draw_symbol(s,code) or s.pads for m in modules):
        pass
    elif code=='XTAL':
        s.pin(1,-40,0,27,0,visible=False)
        s.pin(3,40,0,27,180,visible=False)
        s.pin(2,-20,40,20,90,visible=False)
        s.pin(4,20,40,20,90,visible=False)
        s.poly((-13,-15),(-13,15));s.poly((13,-15),(13,15))
        s.box(-8,-11,8,11,SYMBOL,1.5)
        s.poly((-27,20),(27,20),width=1)
        for xx,yy,k in [(-28,-7,'1'),(28,-7,'3'),(-26,30,'2'),(26,30,'4')]:
            s.text(xx,yy,k,8.5,RED,a='CENTER_MIDDLE')
    else:
        s.standard(code)
    assert set(p['pins'])==set(s.pads),p['ref']
    return s

def rail(sheet,refs,x,y,dx,top,bottom,gap=100):
    """Vertical 2-pin row, with split segments at each T."""
    a=[]; b=[]
    for i,ref in enumerate(refs):
        p=sheet.place(ref,x+dx*i,y,270)
        assert list(parts[ref]['pins'].values())==[top,bottom],(ref,parts[ref]['pins'])
        a.append(p['1']);b.append(p['2'])
    for net,ps,sign in [(top,a,-1),(bottom,b,1)]:
        yy=y+sign*gap//2
        pts=[(xx,yy) for xx,_ in ps]
        sheet.wire(net,[(x-30,yy)]+pts,*[[k,v] for k,v in zip(pts,ps)],
                   label=(x-30,yy+2*sign,'LEFT_TOP' if sign>0 else 'LEFT_BOTTOM'))

def core():
    sh=Sheet(1,'桌面电子相框   /   主控与时钟','U1 内置 64 MB DDR    /    供电与去耦见 02    /    启动卡、串口及 I²C 上拉见 03    /    显示 04    /    按键与 RTC 05    /    音频 06    /    背光及 USB 07')
    t,w,p=sh.text,sh.wire,sh.place
    a=p('U1',365,590,tag=(250,116,'LEFT_MIDDLE'))
    t(480,130,'QFN88   +   EP',10,MUTED,True,'RIGHT_MIDDLE')
    for g in ([5,20,50,67,73],[22,35,71],[30,31,32,34,36],[74,82,89]):
        nodes=[a[str(i)] for i in g]
        bus=[(200,q[1]) for q in nodes]
        w(parts['U1']['pins'][str(g[0])],[(70,bus[0][1])]+bus,
          *[[q,r] for q,r in zip(nodes,bus)],label=(70,bus[0][1]-2,'LEFT_BOTTOM'))
    for num in [33,80,4,81,83,75,76,51,52,70,1,2,3,88,79,68,69]+sum(RIGHT,[]):
        net=parts['U1']['pins'][str(num)]
        if net:sh.flag(net,*a[str(num)],dx=-160 if a[str(num)][0]<365 else 145)
    t(65,957,'触摸由外部 GT911 处理。',10.5,MUTED)
    t(65,977,'PA0 至 PA3 预留。',10.5,MUTED)
    sh.poly((682,105),(682,1032),color=BORDER,width=.7)

    sh.section(720,115,392,'A    24 MHz 主晶振')
    p('Y1',915,220,tag=(915,165,'CENTER_MIDDLE'))
    p('C35',790,275,270);p('C36',1040,275,270)
    w('XI',[(740,220),(790,220),(875,220)],[(790,220),(790,255)],label=(740,218,'LEFT_BOTTOM'))
    w('XO',[(955,220),(1040,220),(1090,220)],[(1040,220),(1040,255)],label=(1090,218,'RIGHT_BOTTOM'))
    w('GND',[(790,295),(790,325),(895,325),(935,325),(1040,325),(1040,295)],
      [(895,260),(895,325)],[(935,260),(935,325)],label=(915,328,'CENTER_TOP'))
    t(720,365,'负载按 CL = 12 pF、杂散约 3 pF 估算，实板复核频偏。',11,MUTED)

    sh.section(1150,115,410,'B    上电复位与手动复位')
    p('R8',1260,195,270);p('C37',1290,280,270)
    p('R9',1375,240);p('SW1',1490,280,270,tag=(1508,274,'LEFT_MIDDLE'))
    sh.flag('V3V20',1260,175,dy=-20)
    w('RESET_N',[(1170,240),(1260,240),(1290,240),(1355,240)],[(1260,215),(1260,240)],[(1290,240),(1290,260)],
      label=(1170,238,'LEFT_BOTTOM'))
    w('KEY_N',[(1395,240),(1490,240),(1490,260)],label=(1488,238,'RIGHT_BOTTOM'))
    w('GND',[(1290,300),(1290,325),(1490,325),(1490,300)],label=(1375,328,'CENTER_TOP'))
    t(1150,365,'RESET_N 低有效。名义 RC 为 100 ms，R9 限制按键放电电流。',11,MUTED)

    sh.section(720,415,392,'C    DDR 参考电压  /  U1.33')
    for ref,x,y in [('R6',850,515),('R7',850,625),('C30',1000,515),('C31',1000,625)]:
        p(ref,x,y,270)
    w('DDR2V5',[(850,495),(850,465),(1000,465),(1000,495)],label=(925,463,'CENTER_BOTTOM'))
    w('SVREF',[(745,555),(850,555),(850,570),(1000,570)],[(850,535),(850,555)],[(850,570),(850,605)],
      [(1000,535),(1000,570),(1000,605)],label=(745,553,'LEFT_BOTTOM'))
    w('GND',[(850,645),(850,665),(1000,665),(1000,645)],label=(925,668,'CENTER_TOP'))
    t(720,714,'两只 1% 等值电阻分压，目标为 DDR2V5 的一半，约 1.25 V。',11,MUTED)

    sh.section(1150,415,410,'D    模拟稳压输出与参考旁路')
    rail(sh,['C27'],1220,520,0,'HPVCC','GND',90)
    rail(sh,['C28'],1460,520,0,'VRA1','GND',90)
    rail(sh,['C29','R5'],1220,650,130,'VRA2','GND',80)

    t(1440,636,'HPVCC 来自片内。',11,RED)
    t(1440,657,'勿接外部电源。',11,RED)

    sh.section(720,767,392,'E    视频参考旁路  /  U1.75、76')
    p('C32',1030,915,270);p('C33',790,915,270);p('C34',910,855)
    w('TV_VRP',[(740,855),(790,855),(890,855)],[(790,855),(790,895)],label=(740,853,'LEFT_BOTTOM'))
    w('TV_VRN',[(930,855),(1030,855),(1090,855)],[(1030,855),(1030,895)],label=(1090,853,'RIGHT_BOTTOM'))
    w('GND',[(790,935),(790,970),(1030,970),(1030,935)],label=(910,973,'CENTER_TOP'))
    t(720,1020,'C34 跨接两个参考端。C32 和 C33 各自返回模拟地。',11,MUTED)
    sh.section(1150,767,410,'F    首次上电检查')
    for y,net,txt in [(831,'V1V1','核心供电，目标 1.10 V。'),
        (872,'DDR2V5','内置 DDR 供电，目标 2.50 V。'),
        (913,'AV2V8','模拟供电，目标 2.80 V。'),
        (954,'V3V20','I/O、卡座、USB 与视频，约 3.200 V。')]:
        t(1160,y,net,12,NET,True)
        t(1260,y,txt,12)
    t(1150,1018,'以 U1.89 公共地为参考。实际启动时序需在样板上测量。',11,MUTED)
    return sh

def power():
    sh=Sheet(2,'5 V 输入与四路电源','J1 输入见 07    /    U2、U3 同步降压    /    U4、U5 线性稳压    /    主控电源脚见 01')
    t,w,p=sh.text,sh.wire,sh.place
    sh.section(35,115,240,'A    直流输入')
    t(35,183,'J1   USB Type-C',15,INK,True)
    t(35,220,'5 V 输入与保护详见 07。',12,MUTED)
    t(35,265,'VIN5V',15,NET,True)
    t(35,293,'供主控四路稳压、音频功放',11.5)
    t(35,315,'和背光恒流升压使用。',11.5)
    t(35,376,'V3V20',15,NET,True)
    t(35,405,'供 LCD、触摸屏、TF 卡、',11.5)
    t(35,427,'时钟支路及串口扩展。',11.5)
    t(35,511,'供电顺序',13,ACCENT,True)
    t(35,540,'各路均从 VIN5V 取电，',11.5)
    t(35,562,'EN / CE 随输入拉高，',11.5)
    t(35,584,'未额外设置时序控制。',11.5)
    t(35,624,'首板同步观测四轨上升沿、',11.5)
    t(35,646,'复位释放和掉电过程。',11.5)
    t(35,668,'上电时序尚未实测。',11.5,RED)
    t(35,691,'R3 / R4 用 0.1% 电阻。',11.5,INK)
    t(35,713,'屏端需保持 3.10 至 3.30 V。',11.5,RED)
    for i,(output,ldo,tip,linear) in enumerate([
          ('V1V1','DDR2V5','核心   /   0.6 × (1 + 100 / 120) = 1.10 V','DDR 供电   /   2.50 V'),
          ('V3V20','AV2V8','I/O   /   0.6 × (1 + 91 / 21) ≈ 3.200 V','模拟供电   /   2.80 V')]):
        y=205+310*i
        sh.section(320,y-90,680,('B' if not i else 'D')+'    '+tip)
        sh.section(1050,y-90,510,('C' if not i else 'E')+'    '+linear)
        p('U'+str(i+2),555,y+40,tag=(500,y-64,'LEFT_MIDDLE'))
        p('C'+str(i*3+1),390,y+80,270)
        p('C'+str(i*3+2),935,y+80,270)
        p('C'+str(i*3+3),840,y+40,270)
        p('R'+str(i*2+1),740,y+40,270)
        p('R'+str(i*2+2),740,y+130,270)
        p('L'+str(i+1),690,y,tag=(690,y-38,'CENTER_MIDDLE'))
        w('VIN5V',[(330,y),(390,y),(455,y),(480,y)],[(390,y),(390,y+60)],
          [(455,y),(455,y+40),(480,y+40)],label=(330,y-2,'LEFT_BOTTOM'))
        w('SW'+str(i+1),[(630,y),(670,y)],label=(650,y-2,'CENTER_BOTTOM'))
        w(output,[(710,y),(740,y),(840,y),(935,y),(990,y)],
          [(740,y),(740,y+20)],[(840,y),(840,y+20)],[(935,y),(935,y+60)],label=(990,y-2,'RIGHT_BOTTOM'))
        w('FB'+str(i+1),[(630,y+80),(740,y+80),(740,y+95),(840,y+95),(840,y+60)],
          [(740,y+60),(740,y+80)],[(740,y+95),(740,y+110)],label=(650,y+78,'LEFT_BOTTOM'))
        w('GND',[(390,y+100),(390,y+165),(455,y+165),(740,y+165),(935,y+165),(935,y+100)],
          [(480,y+80),(455,y+80),(455,y+165)],[(740,y+150),(740,y+165)],
          label=(555,y+168,'CENTER_TOP'))
        p('U'+str(i+4),1295,y+40,tag=(1240,y-64,'LEFT_MIDDLE'))
        p('C'+str(i*2+7),1120,y+80,270)
        p('C'+str(i*2+8),1460,y+80,270)
        w('VIN5V',[(1060,y),(1120,y),(1190,y),(1220,y)],[(1120,y),(1120,y+60)],
          [(1190,y),(1190,y+40),(1220,y+40)],label=(1060,y-2,'LEFT_BOTTOM'))
        w(ldo,[(1370,y),(1460,y),(1550,y)],[(1460,y),(1460,y+60)],
          label=(1550,y-2,'RIGHT_BOTTOM'))
        w('GND',[(1120,y+100),(1120,y+165),(1190,y+165),(1460,y+165),(1460,y+100)],
          [(1220,y+80),(1190,y+80),(1190,y+165)],label=(1295,y+168,'CENTER_TOP'))
    sh.section(35,743,720,'F    数字与模拟去耦   /   U1.5、20、50、67、73、80')
    sh.section(815,743,745,'G    内核与 DDR 去耦   /   U1.22、35、71、30、31、32、34、36')
    rail(sh,['C11','C12','C13','C14','C15'],85,865,95,'V3V20','GND',100)
    rail(sh,['C23','C26'],595,865,95,'AV2V8','GND',100)
    rail(sh,['C16','C17','C18','C24'],880,865,75,'V1V1','GND',100)
    rail(sh,['C19','C20','C21','C22','C25'],1220,865,75,'DDR2V5','GND',100)
    t(35,992,'优先让每组 100 nF 贴近对应供电脚。C26 向 AVCC 提供本地储能。',12,MUTED)
    t(815,992,'C24、C25 分别供内核和 DDR 储能。SVREF 的分压与滤波见 01-C。',12,MUTED)
    return sh

def interfaces():
    sh=Sheet(3,'启动卡、调试与公共总线','microSD 存放引导系统、相册和音乐文件。触摸屏与 RTC 共用 I²C0 总线，UART2 扩展口见 05。')
    t,w,p=sh.text,sh.wire,sh.place
    sh.section(35,115,1030,'A    microSD 启动与媒体存储   /   SD0，4 位总线')
    J=p('J2',725,385,tag=(615,164,'LEFT_MIDDLE'))
    xs=[545,445,345,245,145]
    w('V3V20',[(75,185)]+[(x,185) for x in reversed(xs)],
      *[[(x,185),(x,220)] for x in xs],label=(75,183,'LEFT_BOTTOM'))
    for i,n in enumerate(['1','2','3','7','8']):
        x=xs[i];y=J[n][1];ref='R'+str(11+i)
        p(ref,x,240,270)
        w(parts[ref]['pins']['2'],[(x-80,y),(x,y),J[n]],[(x,260),(x,y)],label=(x-80,y-2,'LEFT_BOTTOM'))
    p('R10',465,425,tag=(465,398,'CENTER_MIDDLE'))
    w('SD_CLK0',[(315,425),(445,425)],label=(315,423,'LEFT_BOTTOM'))
    w('SD_CLK',[(485,425),J['5']],label=(510,423,'LEFT_BOTTOM'))
    p('C38',895,335,270);p('C39',990,335,270)
    w('V3V20',[J['4'],(895,265),(990,265),(990,315)],[(895,265),(895,315)],label=(990,263,'RIGHT_BOTTOM'))
    chain=[(895,J[n][1]) for n in ['6','10','11','12','13']]
    w('GND',[(895,355)]+chain,[(990,355),(990,375),(895,375)],
        *[[J[n],pt] for n,pt in zip(['6','10','11','12','13'],chain)],label=(895,517,'LEFT_TOP'))
    t(45,564,'SD_CLK0 从 U1.56 引出，R10 靠近主控。CMD 与 DAT[3:0] 各有独立 47 kΩ 上拉。',11.5,MUTED)
    t(45,590,'J2 使用 SH-TF-01A 自弹式卡座，9 脚检测悬空，10 至 13 脚接地。断电后插拔。',11.5,MUTED)

    sh.section(1105,115,455,'B    UART0 调试   /   J3')
    j=p('J3',1365,340,tag=(1300,190,'LEFT_MIDDLE'))
    sh.flag('UART_TX',*j['2'],dx=-145);sh.flag('UART_RX',*j['3'],dx=-145)
    sh.flag('GND',*j['1'],dx=90)
    t(1115,480,'TX、RX 均以主控为准。',13,INK,True)
    t(1115,510,'J3.1  共地      J3.2  接适配器 RX      J3.3  接适配器 TX',12)
    t(1115,548,'本板 I/O 约 3.200 V，核对适配器电平，不接 5 V 或 RS-232。',11.5,RED)
    t(1115,575,'调试器不经 J3 供电。',11.5,MUTED)

    sh.section(35,645,741,'C    公共 I²C0 上拉   /   触控与实时时钟')
    p('R16',305,790,270);p('R17',150,790,270)
    w('V3V20',[(65,735),(150,735),(305,735)],[(150,735),(150,770)],[(305,735),(305,770)],label=(65,733,'LEFT_BOTTOM'))
    w('I2C_SDA',[(305,810),(305,845),(530,845)],label=(530,843,'RIGHT_BOTTOM'))
    w('I2C_SCL',[(150,810),(150,905),(530,905)],label=(530,903,'RIGHT_BOTTOM'))
    t(565,845,'PE12  ·  J5.2  ·  U6.5',12,MUTED)
    t(565,905,'PE11  ·  J5.1  ·  U6.6',12,MUTED)
    t(45,978,'GT911 预选 0x5D，PCF8563 使用 0x51，均为 7 位地址。',12.5,INK,True)
    t(45,1010,'若屏端已配上拉，按并联阻值与上升时间决定 R16 和 R17 是否装配。',11.5,MUTED)
    sh.section(815,645,745,'D    运行指示   /   PC0')
    p('R18',1060,830)
    p('D1',1300,830,tag=(1300,790,'CENTER_MIDDLE'))
    w('LED_RUN',[(875,830),(1040,830)],label=(875,828,'LEFT_BOTTOM'))
    w('LED_A',[(1080,830),(1280,830)],label=(1180,828,'CENTER_BOTTOM'))
    w('GND',[(1320,830),(1490,830)],label=(1490,828,'RIGHT_BOTTOM'))
    t(1272,850,'2  A',10,MUTED);t(1311,850,'1  K',10,MUTED)
    t(835,947,'U1.59 输出高电平时绿灯点亮，R18 限流。',12.5,INK,True)
    t(835,976,'可配置为相册加载或 USB 数据传输时闪烁。',11.5,MUTED)
    t(835,1005,'该灯由软件控制，不能用于判断电源是否正常。',11.5,MUTED)
    return sh

def display():
    sh=Sheet(4,'5 英寸显示屏与电容触控','EP5006S-DCT   /   按屏端编号    /    800 × 480    /    RGB666 接 24 位输入    /    GT911 触摸')
    t,w,p=sh.text,sh.wire,sh.place
    sh.section(35,115,765,'A    J4  显示排线   /   40P 上接   /   0.50 mm   /   C19273956')
    A=p('J4',355,590,tag=(265,155,'LEFT_MIDDLE'))
    for no,point in A.items():
        n=int(no);net=parts['J4']['pins'][no]
        if net:sh.flag(net,*point,dx=-145 if point[0]<355 else 145)
    for y,tx in [(230,'背光恒流端  ·  07'),(350,'面板电源 3.200 V'),(430,'时钟经 R19'),(470,'PC3 使能'),(590,'DE 模式'),(870,'固定焊脚接地')]:t(633,y,tx,11,MUTED)
    t(50,1018,'RGB 各低两位接地。J4 上接，J5 下接。元件面开口朝上，左起按屏端编号。',11.5,RED)
    sh.section(840,115,725,'B    J5  触摸排线   /   6P 下接   /   0.50 mm   /   C19273959')
    A=p('J5',1115,360,tag=(1040,166,'LEFT_MIDDLE'))
    for no,point in A.items():
        net=parts['J5']['pins'][no]
        if net:sh.flag(net,*point,dx=-140 if point[0]<1115 else 115)
    p('R21',1410,470,270)
    sh.flag('V3V20',1410,450,dy=-35)
    sh.flag('TP_RST_N',1410,490,dy=25)
    t(1350,240,'3.200 V 供电',12,INK,True)
    t(1350,281,'PE11  时钟',11.5,MUTED)
    t(1350,311,'PE12  数据',11.5,MUTED)
    t(1350,341,'PC2    复位，低有效',11.5,MUTED)
    t(1350,371,'PE10  选址及中断',11.5,MUTED)
    t(855,555,'复位时 PE10 拉低选 0x5D，初始化后转中断输入。触摸排线为 CTP50066，下接。',11.5,MUTED)
    sh.section(840,605,725,'C    时钟、使能与近端旁路')
    p('R19',1050,735)
    w('PCLK_SRC',[(875,735),(1030,735)],label=(875,733,'LEFT_BOTTOM'))
    w('LCD_PCLK',[(1070,735),(1210,735)],label=(1210,733,'RIGHT_BOTTOM'))
    p('R20',1425,735,270);sh.flag('LCD_DISP',1425,715,dy=-35);sh.flag('GND',1425,755,dy=35)
    rail(sh,['C40','C41'],940,910,145,'V3V20','GND',100)
    rail(sh,['C42','C43'],1315,910,145,'V3V20','GND',100)
    t(1010,1018,'J4    /    显示供电',11,ACCENT,True,'CENTER_MIDDLE')
    t(1385,1018,'J5    /    触摸供电',11,ACCENT,True,'CENTER_MIDDLE')
    return sh

def _on(pt,a,b):
    return all(min(x,y)<=v<=max(x,y) for v,x,y in zip(pt,a,b))

def audit(sheets):
    seen=set()
    for sh in sheets:
        assert not seen.intersection(sh.refs)
        seen.update(sh.refs)
        for item,(pt,net) in sh.positions.items():
            hits={n for n,lines in sh.edges.items() for a,b in lines if _on(pt,a,b)}
            assert hits==({net} if net else set()),(item,pt,net,hits)
        for net,lines in sh.edges.items():
            for a,b in lines:
                assert not any(v%5 for v in (*a,*b)),(sh.name,net,a,b)
                for other,segments in sh.edges.items():
                    if other==net:continue
                    for c,d in segments:
                        assert not (_on(a,c,d) or _on(b,c,d)),(sh.name,net,a,b,other,c,d)
    assert seen==set(parts),(seen^set(parts))

def build(out):
    sheets=[core(),power(),interfaces(),display()]+[m.page() for m in modules]
    channels={ref:'$%d%s%d'%(i,page.channel_tags[ref],j) for i,page in enumerate(sorted(sheets,key=lambda x:x.oid),1) for j,ref in enumerate(page.refs,1)}
    Path(__file__).with_name('channels.json').write_text(json.dumps(channels,indent=1),encoding='utf8')
    audit(sheets)
    for sh in sheets:
        sh.save(Path(out)/'sch'/'StillFrame')
    return [sh.name for sh in sheets]


