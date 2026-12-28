"""Frame F, page 07. USB sink, display backlight and ambient light.
Lengths in mm. J1 land coordinates from the C165948 library document.
"""
I,V,G='VIN5V','V3V20','GND'
P,N='LED_AK_P','LED_AK_N'
VB,DM,DP='VBUS_RAW','USB_DM','USB_DP'

def populate(add,c,r):
    pins={'A1B12':G,'A4B9':VB,'B8':'','A5':'CC1','B7':DM,'A6':DP,'A7':DM,'B6':DP,'A8':'','B5':'CC2','B4A9':VB,'B1A12':G,'1':G,'2':G,'3':G,'4':G}
    names=dict(zip(pins,['GND','VBUS','SBU2','CC1','D-','D+','D-','D+','SBU1','CC2','VBUS','GND','SH1','SH2','SH3','SH4']))
    add('J1','USBC','TYPE-C-31-M-12','TYPEC31',pins,names,lcsc='C165948')
    add('F1','FUSE','2A PTC','PPTC1206',[VB,I],mpn='1206 PTC 2A hold, 6V or higher')
    r(70,'5.1k','CC1',G);r(71,'5.1k','CC2',G)
    add('D9','USBTVS','USBLC6-2SC6','ESD6',[DM,G,DP,DP,VB,DM],['IO1','GND','IO2','IO2','VBUS','IO1'],lcsc='C2827654')
    add('U8','LEDCC','TPS61165DBVR','BLDBV',[I,'BL_PWM','BL_SW',G,'BL_COMP',N],['VIN','CTRL','SW','GND','COMP','FB'],lcsc='C58756')
    add('L3','L','10uH','BL4040',[I,'BL_SW'],mpn='SWPA4030S100MT')
    add('D10','D','SS16','BLSMA',[P,'BL_SW'],['K','A'],lcsc='C408259')
    c(70,'4.7uF',I)
    add('C71','C','220nF','C0603',['BL_COMP',G])
    add('C72','C','2.2uF 50V','C1206',[P,G],mpn='2.2uF X7R 50V 1206')
    r(72,'100k','BL_PWM',G)
    add('R73','R','4.53R','R0603',[N,G])
    add('RT1','LDR','GL5528','LDR5',[V,'LDR_TAP'],lcsc='C125627')
    r(74,'10k','LDR_TAP','LIGHT_ADC')
    r(75,'10k','LIGHT_ADC',G)
    c(73,'100nF','LIGHT_ADC')

def locate(at):
    at('J1',4.4,28,270)
    at('R70',8.8,30.35);at('R71',8.8,25.65)
    at('D9',9.92,28)
    at('F1',5.6,34.9)
    at('U8',13.3,49.8)
    at('L3',8.0,49.8,270);at('D10',11.45,45.3,180)
    at('C70',10.9,53.0,180);at('C71',16.5,49.4,270)
    at('C72',16.65,45.35,90)
    at('R72',10.78,49.8,270)
    at('R73',16.7,51.65)
    at('RT1',53,64.25)
    at('R74',56.95,64.95);at('R75',56.95,63.7,180)
    at('C73',56.95,62.45,180)

def lands(fp):
    if fp=='TYPEC31':
        for i,n in enumerate(('B8','A5','B7','A6','A7','B6','A8','B5')):
            yield n,(i-3.5)*.5,2.474,.3,1.3,0
        for n,x in [('A1B12',-3.2),('A4B9',-2.4),('B4A9',2.4),('B1A12',3.2)]:
            yield n,x,2.474,.6,1.3,0
        for n,x in [('1',4.325),('4',-4.325)]:
            yield n,x,1.706,1.20,2.00,1.50
        for n,x in [('2',4.325),('3',-4.325)]:
            yield n,x,-2.474,1.20,1.80,1.20
    elif fp in ('ESD6','BLDBV'):
        dx,w,h=(1.149,1.072,.532) if fp=='ESD6' else (1.35,1.10,.6)
        for i,(x,y) in enumerate([(-dx,.95),(-dx,0),(-dx,-.95),(dx,-.95),(dx,0),(dx,.95)],1):
            yield str(i),x,y,w,h,0
    elif fp=='LDR5':
        for i in range(2):yield str(i+1),3*(i-.5),0,1.6,1.6,.85
    elif fp in ('PPTC1206','BL4040','BLSMA','C1206'):
        pitch,w,h={'PPTC1206':(3.1,1.35,1.9),'BL4040':(3.2,1.5,4.2),'BLSMA':(4.2,1.55,1.8),'C1206':(3.1,1.35,1.9)}[fp]
        for i in range(2):yield str(i+1),pitch*(i-.5),0,w,h,0

def usb_pads(d):
    from board import M
    for i,(n,x,y,w,h,dr) in enumerate(lands('TYPEC31'),1):
        if dr==0:
            d.pad('e'+str(i),n,x,y,w,h,0)
        else:
            d.item('PAD',12,'e'+str(i),num=n,netName='',centerX=M(x),centerY=M(y),padAngle=0,
                   hole=dict(holeType='SLOT',width=M(dr),height=M(.8)),
                   defaultPad=dict(padType='OVAL',width=M(w),height=M(h)),specialPad=[],
                   padOffsetX=0,padOffsetY=0,relativeAngle=90,plated=True,padType='NORMAL',
                   topSolderExpansion=M(.034),bottomSolderExpansion=None,topPasteExpansion=None,
                   bottomPasteExpansion=-1000,connectMode=None,spokeSpace=None,spokeWidth=None,
                   spokeAngle=None,padLen=0)
    for i,x in enumerate((-2.9,2.9)):
        d.pad('e'+str(900+i),'',x,1.206,.6,.6,.6,False)

def silk(d,fp):
    if fp=='BOARD':
        for x,y,t,h in [(4.7,20.8,'J1   USB-C',.85),(4.7,19,'5V   +   DATA',.76),(9.8,34.9,'F1',.72),
                        (13.1,55.14,'LED BOOST',.93),(14,53.1,'U8',.8),(6.95,53.75,'L3',.74),
                        (20.7,46.1,'C72',.72),(20.7,44.73,'50V',.74),(53.0,60.20,'RT1   LIGHT',.79)]:
            if t in ('LED BOOST','U8','L3','C72','50V'):x,y=x+3.7,y+4.5
            d.label(x,y,t,h)
    elif fp=='TYPEC31':
        for s in (-1,1):
            d.line((s*4.55,-1.2),(s*4.55,.34))
        d.line((-3.53,-4.15),(3.53,-4.15))
        d.line((-3.35,3.50),(3.35,3.50))
    elif fp in ('ESD6','BLDBV'):
        for y in (-1.65,1.65):d.line((-.75,y),(.75,y))
        d.line((-1.6,1.68),(-1.33,1.68),.24)
    elif fp=='BLSMA':
        for y in (-1.42,1.42):d.line((-2.45,y),(2.45,y))
        d.line((-1.00,-1.42),(-1.00,1.42),.21)
    elif fp=='LDR5':
        from math import pi,cos,sin
        p=[(2.80*cos(i*pi/24),2.80*sin(i*pi/24)) for i in range(49)]
        for a,b in zip(p,p[1:]):d.line(a,b,.13)
    elif fp=='BL4040':
        for y in (-2.4,2.4):d.line((-1.9,y),(1.9,y))

def draw_symbol(s,code):
    if code=='USBC':
        left=[('B8',-130),('A8',-95),('A5',-45),('B5',0),('1',45),('2',70),('3',95),('4',120)]
        right=[('A4B9',-130),('B4A9',-105),('B7',-55),('A7',-30),('A6',15),('B6',40),('A1B12',95),('B1A12',120)]
        s.block(160,310,left,right)
    elif code=='USBTVS':
        s.block(140,190,[(1,-30),(3,40),(2,70)],[(6,-30),(4,40),(5,-70)])
    elif code=='LEDCC':
        s.block(180,220,[(1,-75,'Power'),(2,0,'IN'),(4,75,'Ground')],[(3,-75,'OUT'),(6,0,'IN'),(5,75,'OUT')])
    elif code in ('FUSE','LDR'):
        s.standard('R')
        if code=='FUSE':s.poly((-11,0),(11,0))
        else:
            for x in [-8,0]:
                s.poly((x-7,-17),(x,-8),(x-5,-9));s.poly((x,-8),(x-1,-13))

def page():
    from schematic import Sheet,INK,RED,MUTED
    sh=Sheet(7,'USB 供电、环境光与屏幕背光','J1 接收 5 V 并提供 USB 2.0 设备接口。U1 采样环境光，再通过 BL_PWM 控制背光恒流。')
    w,p,t=sh.wire,sh.place,sh.text
    sh.section(35,110,945,'A    USB-C 受电端与数据线保护   /   5 V')
    j=p('J1',345,340,tag=(265,154,'LEFT_MIDDLE'))
    u=p('D9',785,315,tag=(715,188,'LEFT_MIDDLE'))
    p('F1',590,210)
    w(VB,[j['B4A9'],(485,235),(485,210),(570,210)],[j['A4B9'],(485,210)],label=(491,208,'LEFT_BOTTOM'))
    w(I,[(610,210),(665,210)],label=(665,208,'RIGHT_BOTTOM'))
    for ref,pin,net,y in [('R70','A5','CC1',295),('R71','B5','CC2',340)]:
        p(ref,155,y,180)
        w(net,[(175,y),j[pin]],label=(185,y-2,'LEFT_BOTTOM'))
    w(G,[(135,295),(85,295),(85,340),(85,460),(210,460),j['4']],[(135,340),(85,340)],
      *[[(210,y),j[n]] for n,y in [('1',385),('2',410),('3',435)]],
      [(210,385),(210,410),(210,435),(210,460)],label=(85,462,'LEFT_TOP'))
    w(DM,[j['B7'],(520,285),u['1']],[j['A7'],(520,310),(520,285)],label=(555,283,'LEFT_BOTTOM'))
    w(DP,[j['A6'],(520,355),u['3']],[j['B6'],(520,380),(520,355)],label=(555,353,'LEFT_BOTTOM'))
    w(G,[j['A1B12'],(490,435),(490,460),(695,460),u['2']],[j['B1A12'],(490,460)],label=(570,462,'LEFT_TOP'))
    for n,name in [('5',VB),('6',DM),('4',DP)]:sh.flag(name,*u[n],dx=90)
    t(45,508,'A5、B5 各接 5.1 kΩ 下拉。D9 保护两条数据线，F1 串接电源。仅接额定电流充足的 5 V 电源。',11.5,MUTED)
    t(45,529,'不请求 PD 升压。连接电脑传图时，应限制背光与音量，并在固件中管理 USB 取电及存储卡访问。',11.5,RED)
    sh.section(1010,110,550,'B    亮度采样   /   LRADC')
    p('RT1',1135,220,tag=(1135,174,'CENTER_MIDDLE'));p('R74',1275,220,tag=(1275,174,'CENTER_MIDDLE'))
    w(V,[(1030,220),(1115,220)],label=(1030,218,'LEFT_BOTTOM'))
    w('LDR_TAP',[(1155,220),(1255,220)],label=(1205,218,'CENTER_BOTTOM'))
    p('R75',1330,350,270);p('C73',1455,350,270)
    w('LIGHT_ADC',[(1295,220),(1330,220),(1330,270),(1455,270),(1455,330)],
      [(1330,270),(1330,330)],[(1455,270),(1540,270)],label=(1540,268,'RIGHT_BOTTOM'))
    w(G,[(1330,370),(1330,420),(1455,420),(1455,370)],label=(1390,422,'CENTER_TOP'))
    t(1025,300,'RT1 朝向机壳透光孔',12,INK,True)
    t(1025,336,'环境越亮，采样电压越高。',11.5,MUTED)
    t(1025,365,'C73 抑制瞬间的亮度波动。',11.5,MUTED)
    t(1025,488,'即使 RT1 短接，两个 10 kΩ 也将标称上限限制在 1.58 V。',11.5,INK)
    t(1025,516,'U1.79 采样范围为 0 至 2 V，软件滤波后更新背光。',11.5,MUTED)
    sh.section(35,566,1525,'C    屏幕恒流升压   /   6 串 3 并，额定总电流约 44 mA')
    b=p('U8',760,795,tag=(675,660,'LEFT_MIDDLE'))
    p('L3',530,640);p('D10',1075,640,tag=(1075,601,'CENTER_MIDDLE'))
    p('C70',220,830,270);p('R72',490,875,270)
    p('C71',930,925,270);p('C72',1355,795,270);p('R73',1155,880,270)
    w(I,[(70,720),(220,720),(370,720),b['1']],[(220,720),(220,810)],[(370,720),(370,640),(510,640)],label=(70,718,'LEFT_BOTTOM'))
    w('BL_PWM',[(310,795),(490,795),b['2']],[(490,795),(490,855)],label=(310,793,'LEFT_BOTTOM'))
    w(G,[(220,850),(220,970),(490,970),(610,970),(930,970),(1155,970),(1355,970),(1355,815)],
      [(490,895),(490,970)],[b['4'],(610,870),(610,970)],[(930,945),(930,970)],
      [(1155,900),(1155,970)],label=(220,972,'LEFT_TOP'))
    w('BL_SW',[(550,640),(975,640),(1055,640)],[b['3'],(975,720),(975,640)],label=(970,638,'RIGHT_BOTTOM'))
    w(P,[(1095,640),(1355,640),(1520,640)],[(1355,640),(1355,775)],label=(1520,638,'RIGHT_BOTTOM'))
    w(N,[b['6'],(1155,795),(1290,795)],[(1155,795),(1155,860)],
      label=(1290,793,'RIGHT_BOTTOM'))
    w('BL_COMP',[b['5'],(930,870),(930,905)],label=(902,868,'CENTER_BOTTOM'))
    t(1518,682,'至 04 页屏幕接口',11.5,INK,True,'RIGHT_MIDDLE')
    t(320,1016,'R72 默认关闭背光。满亮时电流约为 200 mV ÷ 4.53 Ω = 44.2 mA。',12,INK,True)
    t(1015,1016,'LED_AK_N 接到采样电阻上端，不能直接接地。',11.5,RED)
    return sh


