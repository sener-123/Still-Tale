"""Photo frame • RTC with non-rechargeable backup, controls and optional UART2."""
from math import sin, cos, pi
G,V,T='GND','V3V20','VRTC'
keys=[('PWR','KEY_PWR'),('PREV','KEY_PREV'),('NEXT','KEY_NEXT'),('MENU','KEY_MENU')]

def populate(add,c,r):
    add('U6','RTC','PCF8563T','SO8RTC',['RTC_XI','RTC_XO','',G,'I2C_SDA','I2C_SCL','',T],
        ['OSCI','OSCO','INT#','VSS','SDA','SCL','CLKOUT','VDD'],'PCF8563T/5,518','C7440')
    add('Y2','XTAL32','32.768kHz','X3215',['RTC_XI','RTC_XO'],['X1','X2'],'DF2032K76812001','C7294751')
    add('BT1','COIN','CR1220','BS1220',['VBAT',G],['+','-'],'BS-12-B3AA003','C964723')
    add('D5','ORING','BAV70','SOT23RTC',[V,'BAT_AN',T],['A1','A2','K'],'BAV70','C181110')
    r(54,'1k','VBAT','BAT_AN')
    c(50,'100nF',T); c(51,'22pF','RTC_XI')
    for i,(name,net) in enumerate(keys):
        add('SW'+str(i+2),'SW',name,'SW-SMD',[net,G],mpn='TS-1088R-02026')
        r(50+i,'10k',V,net)
    add('J6','WIFI','WIFI UART2','HDR4',[G,V,'UART2_TX','UART2_RX'],['GND','3V20','TX2','RX2'],'1x04 P2.54 TH')
    c(52,'22uF',V); c(53,'100nF',V)

def locate(at):
    at('U6',73.2,45)
    at('Y2',71.93,39.85)
    at('C51',70.75,37.90)
    at('C50',71.65,49.65)
    at('BT1',89,45,180)
    at('D5',76.55,50.5)
    at('R54',77.65,46.65,90)
    for i,y in enumerate([55,41,27,13]):
        at('SW'+str(i+2),108.5,y,90)
        at('R'+str(i+50),104.7,y,270)
    at('J6',73.5,2.2)
    at('C52',72.3,7.98,180)
    at('C53',72.3,6.35,180)

def lands(fp):
    if fp=='SO8RTC':
        for i in range(4):
            yield str(i+1),1.27*(i-1.5),-2.705,.568,1.95,0
            yield str(8-i),1.27*(i-1.5),2.705,.568,1.95,0
    elif fp=='BS1220':
        yield '1',7.75,0,3.75,2.8,0
        yield '2',-7.75,0,4.4,2.8,0
    elif fp=='X3215':
        yield '1',-1.25,0,1.0,1.8,0
        yield '2',1.25,0,1.0,1.8,0
    elif fp=='SOT23RTC':
        for i,(x,y) in enumerate([(1,-.95),(1,.95),(-1,0)],1):
            yield str(i),x,y,1.0,.65,0

def silk(d,fp):
    if fp=='SO8RTC':
        for x in [-2.6,2.6]:d.line((x,-1.95),(x,1.95))
        d.line((-2.7,-3.1),(-2.7,-3.5),.25)
    elif fp=='BS1220':
        for base in (0,pi):
            pts=[(7.5*cos(base+pi*(.10+i/40)),7.5*sin(base+pi*(.10+i/40))) for i in range(33)]
            for p,q in zip(pts,pts[1:]):d.line(p,q,.18)
        d.line((8.45,2.65),(9.55,2.65),.21)
        d.line((9,2.1),(9,3.2),.21)
        d.line((-9.55,2.65),(-8.45,2.65),.21)
    elif fp=='SOT23RTC':
        d.line((.8,-1.67),(1.15,-1.67),.25)
    elif fp=='X3215':
        for y in (-1.2,1.2):d.line((-1.45,y),(1.45,y))
    elif fp=='BOARD':
        for x,y,t,h in [(73.25,51.5,'U6 RTC',.75),(76.4,48.98,'D5',.69),(75.75,39.85,'Y2',.7),
                (89,53.25,'BT1   +   CR1220',.8),(77.45,7.15,'J6  WIFI',.82)]:
            d.label(x,y,t,h)
        for i,label in enumerate(['G','3V20','TX2','RX2']):d.label(69.69+i*2.54,4.58,label,.63)
        for i,((name,net),y) in enumerate(zip(keys,[55,41,27,13])):
            d.label(105.75,y+4.68,'SW%d   %s'%(i+2,name),.78)

def draw_symbol(s,code):
    if code=='RTC':
        s.block(180,250,[(8,-90,'Power'),(1,-30,'IN'),(2,30,'OUT'),(4,90,'Ground')],
                        [(5,-90,'BI'),(6,-30,'IN'),(3,30,'OUT'),(7,90,'OUT')])
    elif code=='XTAL32':
        s.pin(1,-30,0,20,0,visible=False);s.pin(2,30,0,20,180,visible=False)
        for x in [-10,10]:s.poly((x,-14),(x,14))
        s.box(-5,-10,5,10,'#69352B',1.3)
    elif code=='COIN':
        s.pin(1,0,-30,25,270,visible=False);s.pin(2,0,30,25,90,visible=False)
        s.poly((-18,-5),(18,-5),width=1.7);s.poly((-10,5),(10,5),width=3.2)
        s.text(-31,-13,'1 +',10,'#8F3C25',True,'CENTER_MIDDLE')
        s.text(-31,13,'2 −',10,'#8F3C25',True,'CENTER_MIDDLE')
    elif code=='ORING':
        for y,k in [(-35,1),(35,2)]:
            s.pin(k,-60,y,30,0,visible=False)
            s.poly((-30,y),(-17,y))
            s.poly((-17,y-10),(-17,y+10),(0,y),(-17,y-10))
            s.poly((0,y-10),(0,y+10),width=1.8)
            s.poly((0,y),(22,y),(22,0))
            s.text(-46,y-8,str(k),9,'#8F3C25',False,'CENTER_MIDDLE')
        s.dot(22,0);s.pin(3,60,0,38,180,visible=False)
        s.text(45,-8,'3',9,'#8F3C25',False,'CENTER_MIDDLE')
    elif code=='WIFI':
        s.block(150,240,[(2,-90),(3,-30),(4,30),(1,90)],[])
    else:return False
    return True

def page():
    from schematic import Sheet,INK,MUTED,RED
    sh=Sheet(5,'时钟备份、实体按键与扩展','U6 与触摸控制器共享 I²C 总线。纽扣电池仅维持时钟，四个按键由软件处理。J6 预留给外接串口无线模块。')
    t,p,w,f=sh.text,sh.place,sh.wire,sh.flag
    sh.section(35,115,505,'A    时钟供电与隔离')
    sh.section(580,115,980,'B    实时时钟   /   I²C 七位地址 0x51')
    p('BT1',135,360,tag=(175,355,'LEFT_MIDDLE'))
    p('R54',235,290)
    p('D5',365,255,tag=(345,165,'LEFT_MIDDLE'))
    w('VBAT',[(135,330),(135,290),(215,290)],label=(135,288,'LEFT_BOTTOM'))
    w('BAT_AN',[(255,290),(305,290)],label=(280,287,'CENTER_BOTTOM'))
    f(G,135,390,dy=30)
    f(V,305,220,dx=-170)
    f(T,425,255,dx=85)
    t(45,465,'D5 为共阴极双二极管，3 脚接 VRTC。',12,INK,True)
    t(45,492,'BT1 使用 3 V 一次电池，正极朝上。R54 限流。',11.5,MUTED)
    t(45,519,'备份时不向主控和 I²C 上拉供电。',11.5,MUTED)

    a=p('U6',1160,325,tag=(1070,156,'LEFT_MIDDLE'))
    p('Y2',900,325,270,tag=(917,317,'LEFT_MIDDLE'))
    p('C51',790,355,270);p('C50',685,325,270)
    w(T,[(625,235),(685,235),(1050,235)],[(685,235),(685,305)],label=(625,233,'LEFT_BOTTOM'))
    w('RTC_XI',[(790,335),(790,295),(900,295),(1050,295)],label=(1050,293,'RIGHT_BOTTOM'))
    w('RTC_XO',[(900,355),(1050,355)],label=(1050,353,'RIGHT_BOTTOM'))
    w(G,[(685,345),(685,415),(790,415),(1050,415)],[(790,375),(790,415)],label=(1050,417,'RIGHT_TOP'))
    f('I2C_SDA',*a['5'],dx=170);f('I2C_SCL',*a['6'],dx=170)
    t(600,465,'Y2 的负载电容为 12.5 pF。OSCO 内置电容，OSCI 外接 C51，按样板频偏微调。',12,INK,True)
    t(600,492,'SDA 与 SCL 共用 R16、R17 上拉。INT# 和 CLKOUT 悬空，读取时间时检查低压标志 VL。',11.5,MUTED)
    t(600,519,'掉电后仅保留计时。首次安装电池或 VL 置位后，重新校准日期和时间。',11.5,MUTED)

    sh.section(35,570,920,'C    面板按键   /   独立上拉，低电平有效')
    xs=[145,375,605,835]
    w(V,[(60,655)]+[(x,655) for x in xs],* [[(x,655),(x,695)] for x in xs],label=(60,653,'LEFT_BOTTOM'))
    w(G,[(60,920)]+[(x,920) for x in xs],* [[(x,875),(x,920)] for x in xs],label=(60,922,'LEFT_TOP'))
    for i,(x,(name,net)) in enumerate(zip(xs,keys)):
        p('R'+str(i+50),x,715,270);p('SW'+str(i+2),x,855,270,tag=(x+22,847,'LEFT_MIDDLE'))
        w(net,[(x,735),(x,790),(x,835)],[(x,790),(x+100,790)],label=(x+100,788,'RIGHT_BOTTOM'))
        t(x,966,['PE2   待机','PE3   上一张','PE4   下一张','PE5   菜单'][i],12,INK,True,'CENTER_MIDDLE')
    t(50,1015,'SW2 控制软件待机和唤醒。按键需软件消抖，硬复位使用 SW1。',11.5,MUTED)

    sh.section(985,570,575,'D    可选 Wi-Fi 扩展   /   3.200 V UART2')
    j=p('J6',1430,800,tag=(1360,631,'LEFT_MIDDLE'))
    p('C52',1050,800,270);p('C53',1150,800,270)
    w(V,[(1050,780),(1050,710),(1150,710),(1335,710)],[(1150,710),(1150,780)],label=(1050,708,'LEFT_BOTTOM'))
    w(G,[(1050,820),(1050,890),(1150,890),(1335,890)],[(1150,820),(1150,890)],label=(1050,892,'LEFT_TOP'))
    f('UART2_TX',*j['3'],dx=-105);f('UART2_RX',*j['4'],dx=-105)
    t(1000,956,'J6.1   GND      2   3.200 V 输出      3   主控 TX      4   主控 RX',12,INK,True)
    t(1000,985,'外接模块须具备自身启动外围，TX 和 RX 交叉连接。',11.5,MUTED)
    t(1000,1014,'接入前确认电源峰值裕量，避免向 3.200 V 端反灌。',11.5,RED)
    return sh



