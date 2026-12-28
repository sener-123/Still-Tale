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

def board_silk(d):
    d.label(88,21.1,'U7',.85)
    d.label(81.2,24,'Q7',.76)
    d.label(89.5,8.4,'J7   SH 1.0',.8)
    d.label(89.5,10.1,'SPK    8R',.78)
    for x in (86.1,92.9):d.line((x-.44,3.5),(x+.44,3.5),.17)
    d.line((86.1,3.06),(86.1,3.94),.17)
