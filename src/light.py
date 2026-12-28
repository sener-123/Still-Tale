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

def board_silk(d):
    for x,y,t,h in [(4.7,20.8,'J1   USB-C',.85),(4.7,19,'5V   +   DATA',.76),(9.8,34.9,'F1',.72),
                    (13.1,55.14,'LED BOOST',.93),(14,53.1,'U8',.8),(6.95,53.75,'L3',.74),
                    (20.7,46.1,'C72',.72),(20.7,44.73,'50V',.74),(53.0,60.20,'RT1   LIGHT',.79)]:
        if t in ('LED BOOST','U8','L3','C72','50V'):x,y=x+3.7,y+4.5
        d.label(x,y,t,h)
