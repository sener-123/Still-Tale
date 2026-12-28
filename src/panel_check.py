"""Independent order-specific cross-check for the 40+6 pin EP5006S-DCT assembly."""
from pathlib import Path
import csv, json
from preview import read_doc
base=Path(__file__).resolve().parents[1]
reports=base/'reports'
def get(s):
    obj=json.loads((reports/(s+'_netlist.json')).read_text(encoding='utf8'))
    return {v['props']['Designator']:v for v in obj['components'].values()}
docs=[get(s) for s in ('sch','pcb')]
pcb=read_doc(base/'StillFrame/pcb/StillFrame F.epcb2')
pads={(v['ref'],int(v['num'])):v for v in pcb['pads'] if v['ref'] in ('J4','J5','J7')}
def net(pin,doc):
    ref,n=pin.split('.')
    return doc[ref]['pinInfoMap'][n]['net'] or ''
def check(pin,name,expect,peers=(),note=''):
    ref,n=pin.split('.')
    a,b=(net(pin,d) for d in docs)
    assert a==b==expect==pads[ref,int(n)]['net'],(pin,a,b,expect)
    for peer in peers:
        assert all(net(peer,d)==expect and expect for d in docs),peer
    x=pads[ref,int(n)]['x']
    y=pcb['h']-pads[ref,int(n)]['y']
    rows.append([ref,n,name,expect or 'NC',a or 'NC',b or 'NC',' '.join(peers),round(x,5),round(y,5),note,'OK'])
rows=[]
# EP5006S-DCT pp.4-7, with the separate capacitive panel. XR/YD/XL/YU only apply to the resistive option.
check('J4.1','LED-','LED_AK_N',['U8.6','R73.1'],'阴极经电流检测电阻回地')
check('J4.2','LED+','LED_AK_P',['D10.1','C72.1'],'升压输出')
check('J4.3','GND','GND')
check('J4.4','VDD','V3V20',['C40.1','C41.1','L2.2'])
for channel,first,source in [('R',5,[18,19,21,23,24,25]),('G',13,[12,13,14,15,16,17]),('B',21,[6,7,8,9,10,11])]:
    for i in range(8):
        key=channel+str(i)
        if i<2:check('J4.'+str(i+first),key,'GND',note='RGB666 低位固定为零')
        else:check('J4.'+str(i+first),key,'LCD_'+key,['U1.'+str(source[i-2])])
check('J4.29','GND','GND')
check('J4.30','DCLK','LCD_PCLK',['R19.2'],'U1.26 经 R19 串联 22 Ω')
assert all(net('U1.26',d)==net('R19.1',d)=='PCLK_SRC' for d in docs)
check('J4.31','DISP','LCD_DISP',['U1.62','R20.1'])
check('J4.32','HSYNC','LCD_HS',['U1.28'])
check('J4.33','VSYNC','LCD_VS',['U1.29'])
check('J4.34','DE','LCD_DE',['U1.27'])
check('J4.35','NC','')
check('J4.36','GND','GND')
for i,x in enumerate(('XR','YD','XL','YU'),37):check('J4.'+str(i),x,'',note='仅电阻触摸用，电容版悬空')
# EP5006S-DCT overall drawing p4 plus CTP50066 drawing p5. Contacts on opposite faces.
check('J5.1','RST','TP_RST_N',['U1.61','R21.2'],'低有效复位')
check('J5.2','VCC','V3V20',['C42.1','C43.1','L2.2'])
check('J5.3','GND','GND')
check('J5.4','INT','TP_INT',['U1.39'],'选址后转中断输入')
check('J5.5','SDA','I2C_SDA',['U1.37','R16.2','U6.5'])
check('J5.6','SCL','I2C_SCL',['U1.38','R17.2','U6.6'])
for d in docs:
    for ref,num in [('J4','C19273956'),('J5','C19273959'),('J7','C160402')]:
        assert d[ref]['props']['Supplier Part']==num
    assert net('R21.1',d)==net('R16.1',d)==net('R17.1',d)=='V3V20'
    assert d['R73']['props']['Supplier Part']=='C482861'
def geom(ref,n,x,y,w,h):
    pad=pads[ref,n]
    got=[pad['x'],pcb['h']-pad['y'],pad['w'],pad['h']]
    assert max(abs(e-v) for e,v in zip([x,y,w,h],got))<1e-4,(ref,n,got)
for ref,n,off,width,org in [('J4',40,26.21,20.50,63.25),('J5',6,26.21+20.50+50.73,3.50,63.85)]:
    # Pin 1 on the left after folding around a horizontal axis behind the display.
    center=off+width/2-(120.70-112)/2
    for i in range(n):
        geom(ref,i+1,center-(n-1)*.25+i*.50,org-1.40,.33,1.80)
    for i,sign in enumerate((-1,1),n+1):
        check(ref+'.'+str(i),'HOLD','GND',note='固定焊脚，不计入排线')
        geom(ref,i,center+sign*(.25*(n-1)+1.95),org+.64,2.50,2.80)
assert abs(pads['J5',1]['x']+1.25-(120.7-21.51-4.35))<.0001
assert len(pads)==54
check('J7.1','SPK+','SPK_P',['U7.8'])
check('J7.2','SPK-','SPK_N',['U7.5','R66.2'])
for i in (3,4):check('J7.'+str(i),'HOLD','',note='固定焊脚')
for i,dx in enumerate((-.5,.5),1):geom('J7',i,89.5+dx,5.2375,.6,1.55)
for i,dx in enumerate((1.8,-1.8),3):geom('J7',i,89.5+dx,1.3625,1.2,1.8)
with (reports/'panel-check.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['接口','脚号','屏端定义或端子','应接网络','原理图实读','PCB 实读','同网复核点','X_mm','Y_mm','说明','结果'])
    w.writerows(rows)
print('Verified 40 LCD, 6 touch, 2 speaker contacts and 6 retaining tabs.')
