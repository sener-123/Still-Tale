"""StillFrame F. Master connectivity table. Empty strings mean deliberately open."""
from hashlib import sha256
def uid(s):
    return sha256(('StillFrame-F/'+s).encode()).hexdigest()[:16]
parts={}
def add(ref,kind,value,fp,nets,names=None,mpn='',lcsc=''):
    if isinstance(nets,list): nets=dict(enumerate(nets,1))
    if not names: names=list(nets.keys())
    if isinstance(names,list): names=dict(enumerate(names,1))
    assert set(map(str,names))==set(map(str,nets)) and ref not in parts, ref
    parts[ref]=dict(ref=ref,kind=kind,value=value,fp=fp,pins={str(k):v for k,v in nets.items()},names={str(k):str(v) for k,v in names.items()},mpn=mpn or value,lcsc=lcsc)
G='GND'; V='V3V20'; A='AV2V8'; D='DDR2V5'; K='V1V1'; I='VIN5V'; S='SVREF'
ns=['HPL','HPCOMFB','HPCOM','HPVCC','VCC-IO']+['PD%d'%i for i in range(14)]+['VCC-IO','PD14','VDD-CORE']+['PD%d'%i for i in range(15,22)]+['VCC-DRAM']*3+['SVREF','VCC-DRAM','VDD-CORE','VCC-DRAM']+['PE%d'%i for i in range(12,-1,-1)]+['VCC-IO','HOSCI','HOSCO']+['PF%d'%i for i in range(5,-1,-1)]+['PC0','PC1','PC2','PC3','PA3/TPY2','PA2/TPY1','PA1/TPX2','PA0/TPX1','UVCC','USB-DM','USB-DP','RESET#','VDD-CORE','TVOUT','TVCC','TVGND','TV_VRN','TV_VRP','TVIN1','TVIN0','LRADC','AVCC','VRA1','AGND','VRA2','FMINL','FMINR','LINL','MICIN','HPR','EP/GND']
assert len(ns)==89
io={4:'HPVCC',5:V,20:V,22:K,30:D,31:D,32:D,33:S,34:D,35:K,36:D,37:'I2C_SDA',38:'I2C_SCL',48:'UART_TX',49:'UART_RX',50:V,51:'XI',52:'XO',53:'SD_D2',54:'SD_D3',55:'SD_CMD',56:'SD_CLK0',57:'SD_D0',58:'SD_D1',67:V,70:'RESET_N',71:K,73:V,74:G,75:'TV_VRN',76:'TV_VRP',80:A,81:'VRA1',82:G,83:'VRA2',89:G}
# Parallel RGB666. Component order B,G,R follows D2..7, D10..15, D18..23.
rgbpins=[*range(6,20),21,*range(23,30)]
pixelbus=['LCD_'+ch+str(i) for ch in 'BGR' for i in range(2,8)]
io.update(zip(rgbpins,pixelbus+['PCLK_SRC','LCD_DE','LCD_HS','LCD_VS']))
io.update({1:'HPL',2:'HPCOM_FB',3:'HPCOM',88:'HPR',39:'TP_INT',40:'AMP_EN',41:'UART2_RX',42:'UART2_TX',
           43:'BL_PWM',44:'KEY_MENU',45:'KEY_NEXT',46:'KEY_PREV',47:'KEY_PWR',59:'LED_RUN',61:'TP_RST_N',62:'LCD_DISP',
           68:'USB_DM',69:'USB_DP',79:'LIGHT_ADC'})
add('U1','SOC','F1C200S','QFN88',[io.get(i,'') for i in range(1,90)],ns,lcsc='C2879851')
def c(i,v,a,b=G):
    fp='C0805' if v in ('10uF','22uF') else 'C0603'
    add('C'+str(i),'C',v,fp,[a,b])
def r(i,v,a,b):
    add('R'+str(i),'R',v,'R0603',[a,b])

for i,(v,rt,rb) in enumerate([(K,'100k','120k'),(V,'91k 0.1%','21k 0.1%')]):
    sw='SW'+str(i+1); fb='FB'+str(i+1)
    add('U'+str(i+2),'BUCK','SY8088AAC','SOT23-5',[I,G,sw,I,fb],['EN','GND','LX','IN','FB'],lcsc='C79313')
    add('L'+str(i+1),'L','2.2uH','L3030',[sw,v],mpn='SWPA3015S2R2MT')
    r(1+2*i,rt,v,fb);r(2+2*i,rb,fb,G)
    c(1+3*i,'10uF',I);c(2+3*i,'22uF',v);c(3+3*i,'22pF',v,fb)


for i,(net,volt,code) in enumerate([(D,25,'C194395'),(A,28,'C53099')]):
    add('U'+str(i+4),'LDO',f'ME6211C{volt}M5G-N','SOT23-5',[I,G,I,'',net],['IN','GND','CE','NC','OUT'],lcsc=code)
    c(7+2*i,'1uF',I);c(8+2*i,'4.7uF',net)
for i,v in enumerate([V,V,V,V,V,K,K,K,D,D,D,D,A],11): c(i,'100nF',v)
c(24,'10uF',K);c(25,'10uF',D);c(26,'10uF',A);c(27,'10uF','HPVCC')
c(28,'1uF','VRA1');c(29,'4.7uF','VRA2');r(5,'200k','VRA2',G)
r(6,'2k',D,S);r(7,'2k',S,G);c(30,'100nF',D,S);c(31,'100nF',S)
c(32,'4.7uF','TV_VRN');c(33,'4.7uF','TV_VRP');c(34,'10uF','TV_VRP','TV_VRN')
add('Y1','XTAL','24MHz','X3225',['XI',G,'XO',G],['X1','GND','X2','GND'],'24 MHz 3225-4 CL=12pF')
c(35,'18pF','XI');c(36,'18pF','XO')
r(8,'10k',V,'RESET_N'); c(37,'10uF','RESET_N');r(9,'51R','RESET_N','KEY_N')
add('SW1','SW','RESET','SW-SMD',['KEY_N',G],mpn='TS-1088R-02026')
add('J2','SD','microSD','TF01A',['SD_D2','SD_D3','SD_CMD',V,'SD_CLK',G,'SD_D0','SD_D1','',G,G,G,G],['DAT2','CD/DAT3','CMD','VDD','CLK','VSS','DAT0','DAT1','CD','SH1','SH2','SH3','SH4'],'SH-TF-01A','C22383473')
r(10,'22R','SD_CLK0','SD_CLK')
for i,n in enumerate(['SD_D2','SD_D3','SD_CMD','SD_D0','SD_D1'],11):r(i,'47k',V,n)
c(38,'10uF',V);c(39,'100nF',V)
add('J3','UART','UART0','HDR3',[G,'UART_TX','UART_RX'],['GND','TX','RX'],'1x03 P2.54 TH')

r(16,'2.2k',V,'I2C_SDA'); r(17,'2.2k',V,'I2C_SCL')
r(18,'1k','LED_RUN','LED_A')
add('D1','LED','GREEN','LED0603',[G,'LED_A'],['K','A'],'Green 0603')



import rtc, audio, light
modules=(rtc,audio,light)
# Custom FPC numbers follow the panel drawing, not the connector library's reading direction.
disp_names=['LED_K','LED_A','GND','VDD']+[f'{ch}{i}' for ch in 'RGB' for i in range(8)]+['GND','DCLK','DISP','HSYNC','VSYNC','DE','NC','GND','NC','NC','NC','NC','SH1','SH2']
disp_nets=['LED_AK_N','LED_AK_P',G,V]+[G if i<2 else 'LCD_'+ch+str(i) for ch in 'RGB' for i in range(8)]+[G,'LCD_PCLK','LCD_DISP','LCD_HS','LCD_VS','LCD_DE','',G,'','','','',G,G]
add('J4','PANEL','LCD 40P','FPC40',disp_nets,disp_names,'HC-FPC-0.5-40P-CSH20')
add('J5','TOUCH','CTP 6P','FPC6',['TP_RST_N',V,G,'TP_INT','I2C_SDA','I2C_SCL',G,G],
    ['RST','VCC','GND','INT','SDA','SCL','SH1','SH2'],'HC-FPC-0.5-6P-CXH20')
r(19,'22R','PCLK_SRC','LCD_PCLK');r(20,'10k','LCD_DISP',G)
r(21,'10k',V,'TP_RST_N')
c(40,'4.7uF',V);c(41,'100nF',V);c(42,'1uF',V);c(43,'100nF',V)
for mod in modules:mod.populate(add,c,r)

# All 52 catalog records verified by JLCEDA lib_Device.getByLcscIds.
# This maps purchase fields only. Preserve local symbols, lands and logical numbering.
from pathlib import Path
import json
catalog=json.loads(Path(__file__).with_name('catalog.json').read_text(encoding='utf8'))
mapped=set()
for code,rec in catalog.items():
    for ref in rec['refs']:
        assert ref not in mapped and (not parts[ref]['lcsc'] or parts[ref]['lcsc']==code),ref
        mapped.add(ref)
        parts[ref].update(lcsc=code,mpn=rec['Manufacturer Part'])
assert mapped==set(parts)
def purchase(p):
    return {key:val for key,val in catalog[p['lcsc']].items() if key!='refs' and val}

# Retain local UUIDs and local pad definitions, naming packages from the verified catalog.
registry=json.loads(Path(__file__).with_name('registry.json').read_text(encoding='utf8'))
package_titles={}
for p in parts.values():
    entry=registry[p['lcsc']]
    key=p['fp']
    caption=entry['footprintName']
    assert caption and entry['deviceUuid'] and entry['footprintUuid'],p['lcsc']
    assert package_titles.setdefault(key,caption)==caption
def pattern_title(key):
    return package_titles[key]
