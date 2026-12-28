"""Photo frame • RTC with non-rechargeable backup, controls and optional UART2."""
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

def board_silk(d):
    for x,y,t,h in [(73.25,51.5,'U6 RTC',.75),(76.55,53.45,'D5',.69),(75.75,39.85,'Y2',.7),
            (89,53.25,'BT1   +   CR1220',.8),(77.45,7.15,'J6  WIFI',.82)]:
        d.label(x,y,t,h)
    for i,label in enumerate(['G','3V20','TX2','RX2']):d.label(69.69+i*2.54,4.58,label,.63)
    for i,((name,net),y) in enumerate(zip(keys,[55,41,27,13])):
        d.label(105.75,y+4.68,'SW%d   %s'%(i+2,name),.78)
