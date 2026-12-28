"""F1C200s audio, FS_F1C200s_V10 p.11 and IDCHIP 8002A V1.1 fig.3."""
I,V,G='VIN5V','V3V20','GND'

def populate(add,c,r):
    # Output compensation and capless common-mode feedback on the codec side.
    for i,net in enumerate(['HPL','HPR','HPCOM'],60):
        z=net+'_RC'
        c(i,'100nF',net,z)
        r(i,'22R',z,G)
    r(63,'0R','HPCOM','HPCOM_FB')
    # Both channels are AC coupled separately and summed by the inverting input.
    c(63,'1uF','HPL','L_AC'); r(64,'47k','L_AC','AMP_MIX')
    c(64,'1uF','HPR','R_AC'); r(65,'47k','R_AC','AMP_MIX')
    r(66,'47k','AMP_MIX','SPK_N')
    c(65,'1uF','AMP_BYP')
    c(66,'100nF',I);c(67,'10uF',I)
    r(67,'10k',I,'AMP_SD')
    r(68,'100k','AMP_GATE',G)
    r(69,'100R','AMP_EN','AMP_GATE')
    add('Q7','AMUTE','AO3400A','SOT23',['AMP_GATE',G,'AMP_SD'],['G','S','D'],lcsc='C20917')
    add('U7','AMP','8002A','AUDIO8',['AMP_SD','AMP_BYP','AMP_BYP','AMP_MIX','SPK_N',I,G,'SPK_P'],
        ['SD','BYP','INP*','INN','VO1','VDD','GND','VO2'],mpn='8002A',lcsc='C329448')
    add('J7','SPEAKER','SH 1.0 2P','SH2',['SPK_P','SPK_N','',''],['SPK+','SPK-','TAB','TAB'],mpn='SM02B-SRSS-TB(LF)(SN)',lcsc='C160402')

def locate(at):
    for i,y in enumerate([34.35,35.60,33.1],60):
        at('C'+str(i),29.0,y,180)
        at('R'+str(i),27.15,y,180)
    at('R63',31.0,33.1)
    # Keep the amplifier and all local parts grouped next to the south-facing SH connector.
    put=at
    def at(ref,x,y,a=0):put(ref,x+3.2,y-8,a)
    at('U7',84.8,25)
    at('C63',75.4,23.65);at('C64',75.4,21.95)
    at('R64',78.1,23.65);at('R65',78.1,21.95)
    at('R66',84.8,21.55)
    at('C65',79.80,25.75,270)
    at('C66',89.35,25.0,90); at('C67',91.0,25.0,90)
    at('Q7',78.0,29.5,180)
    at('R69',75.35,30.45);at('R68',75.35,28.55,180)
    at('R67',80.6,29.75,270)
    put('J7',89.5,3.30)

def lands(fp):
    if fp=='AUDIO8':
        # Library footprint 9a7a99f8efd1447bb8a97e5685d724e2 rotated clockwise.
        for n in range(1,9):
            yield str(n),(-2.6825 if n<=4 else 2.6825), (2.5-n if n<=4 else n-6.5)*1.27,1.865,.630,0

def silk(d,fp):
    if fp=='AUDIO8':
        for y in (-2.7,2.7):d.line((-1.85,y),(1.85,y))
        d.line((-3.4,2.74),(-3.0,2.74),.28)
    if fp=='BOARD':
        d.label(88,21.1,'U7',.85)
        d.label(81.2,24,'Q7',.76)
        d.label(89.5,8.4,'J7   SH 1.0',.8)
        d.label(89.5,10.1,'SPK    8R',.78)
        for x in (86.1,92.9):d.line((x-.44,3.5),(x+.44,3.5),.17)
        d.line((86.1,3.06),(86.1,3.94),.17)
    if fp=='SH2':
        for x in (-2.02,2.02):d.line((x,-.65),(x,1.67))
        d.line((-2.02,1.67),(-1.22,1.67))
        d.line((2.02,1.67),(1.22,1.67))
        d.line((-.8,-2.64),(.8,-2.64))
        d.line((-.68,3.12),(-.32,3.12),.23)

def draw_symbol(s,code):
    if code=='AMP':
        s.block(210,235,[(1,-85,'IN'),(2,-25),(3,25),(4,85,'IN')],
                [(6,-85,'Power'),(7,-25,'Ground'),(8,25,'OUT'),(5,85,'OUT')])
    elif code=='SPEAKER':
        s.block(120,115,[(1,-30),(2,30)],[(3,-30),(4,30)])
    elif code=='AMUTE':
        s.pin(1,-50,0,36,0,'IN',False)
        s.pin(3,20,-50,30,270,visible=False)
        s.pin(2,20,50,30,90,visible=False)
        s.poly((-14,-20),(-14,20),width=2)
        for y in (-20,0,20):
            s.poly((-6,y-6),(-6,y+6),width=2)
            s.poly((-6,y),(20,y))
        s.poly((20,0),(20,20))
        s.poly((3,-4),(-5,0),(3,4),closed=True)
        s.text(-30,-10,'1  G',9,a='CENTER_MIDDLE')
        s.text(28,-34,'3  D',9)
        s.text(28,34,'2  S',9)
    else:return False
    return True

def page():
    from schematic import Sheet,INK,RED,MUTED
    sh=Sheet(6,'背景音乐与单声道功放','左右声道分别隔直、限流后混合。U7 采用 5 V 供电，外接 8 Ω 扬声器。上电时默认关闭功放。')
    t,p,w=sh.text,sh.place,sh.wire
    sh.section(35,110,705,'A    编解码器输出补偿与共模反馈   /   U1')
    for n,net,y in [(60,'HPL',195),(61,'HPR',270),(62,'HPCOM',345)]:
        p('C'+str(n),355,y);p('R'+str(n),560,y)
        if n==62:
            w(net,[(80,y),(225,y),(335,y)],[(225,y),(225,410),(335,410)],label=(80,y-2,'LEFT_BOTTOM'))
        else:sh.flag(net,335,y,dx=-255)
        w(net+'_RC',[(375,y),(540,y)],label=(455,y-2,'CENTER_BOTTOM'))
    w(G,[(580,195),(675,195),(675,270),(675,345),(675,380)],[(580,270),(675,270)],[(580,345),(675,345)],label=(675,382,'CENTER_TOP'))
    p('R63',355,410)
    sh.flag('HPCOM_FB',375,410,dx=180)
    t(50,464,'U1.3 与 U1.2 经 R63 闭合反馈。HPCOM 不接地，HPVCC 的去耦见 C27。',11.5,MUTED)
    sh.section(795,110,770,'B    关断与电平转换   /   PE9')
    p('Q7',1210,320,tag=(1300,310,'LEFT_MIDDLE'))
    p('R67',1230,195,270)
    p('R68',1085,370,270)
    p('R69',995,320)
    sh.flag(I,1230,175,dy=-15)
    w('AMP_SD',[(1230,215),(1230,245),(1230,270)],[(1230,245),(1470,245)],label=(1470,243,'RIGHT_BOTTOM'))
    sh.flag('AMP_EN',975,320,dx=-135)
    w('AMP_GATE',[(1015,320),(1085,320),(1160,320)],[(1085,320),(1085,350)],label=(1048,318,'CENTER_BOTTOM'))
    w(G,[(1085,390),(1085,410),(1230,410),(1230,370)],label=(1230,412,'CENTER_TOP'))
    t(810,464,'U1.40 为高时 Q7 导通，SD 拉低后播放。先静音并配置音量，再使能功放。',11.5,MUTED)
    sh.section(35,510,1530,'C    电阻混音、桥接输出与扬声器   /   8002A')
    p('U7',830,725,tag=(725,563,'LEFT_MIDDLE'))
    p('J7',1410,780,tag=(1350,682,'LEFT_MIDDLE'))
    sh.flag('AMP_SD',705,640,dx=-135)
    p('C65',555,700,180,tag=(555,660,'CENTER_MIDDLE'))
    w('AMP_BYP',[(575,700),(610,700),(705,700)],[(610,700),(610,750),(705,750)],label=(655,698,'CENTER_BOTTOM'))
    sh.flag(G,535,700,dx=-85)
    for i,src,ac,y in [(0,'HPL','L_AC',755),(1,'HPR','R_AC',865)]:
        p('C'+str(63+i),195,y);p('R'+str(64+i),380,y)
        sh.flag(src,175,y,dx=-100)
        w(ac,[(215,y),(360,y)],label=(285,y-2,'CENTER_BOTTOM'))
    w('AMP_MIX',[(400,755),(480,755),(480,810),(480,865),(400,865)],
      [(480,810),(530,810),(705,810)],[(530,810),(530,920),(810,920)],label=(650,808,'CENTER_BOTTOM'))
    p('R66',830,920)
    p('C66',1085,670,270);p('C67',1190,670,270)
    w(I,[(955,640),(1085,640),(1190,640),(1250,640)],[(1085,640),(1085,650)],[(1190,640),(1190,650)],label=(1250,638,'RIGHT_BOTTOM'))
    w(G,[(955,700),(1085,700),(1190,700),(1250,700)],[(1085,690),(1085,700)],[(1190,690),(1190,700)],label=(1250,702,'RIGHT_TOP'))
    w('SPK_P',[(955,750),(1330,750)],label=(1200,748,'CENTER_BOTTOM'))
    w('SPK_N',[(955,810),(1045,810),(1330,810)],[(1045,810),(1045,920),(850,920)],label=(1200,808,'CENTER_BOTTOM'))
    t(1250,897,'J7    SH 1.0 侧插   /   8 Ω  2 W',13,INK,True)
    t(1250,922,'1 正 2 负，3 / 4 固定脚悬空。',12,RED,True)
    t(1250,947,'桥接输出，两端均不可接地。',11.5,RED)
    t(50,981,'R64、R65 分别接入两个声道，避免短接左右输出。R66 从 VO1 反馈至 INN。音量由主控调节，首次播放请从低音量开始。',12,MUTED)
    t(50,1010,'*  按英锐芯 8002A V1.1 图 3 将 3 脚与 2 脚相连。该版手册引脚表将 3 脚标为 NC，采购时需与供应商复核。',11.5,RED)
    return sh

