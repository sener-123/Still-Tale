"""1:1 A4 reference for StillFrame F and EP5006S-DCT, drawing v0.0, page 4.

Run fit.py [REPORTS_DIR] after generating ports.json and port_check.json.
Panel dimensions reference the front view. The PCB faces the rear with
the lower edge of the display at the top of the component-side drawing.
"""
from pathlib import Path
import json
import sys
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
r=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parents[1]/'reports'
d=json.loads((r/'ports.json').read_text(encoding='utf8'))
checks=json.loads((r/'port_check.json').read_text('utf8'))['ports']
W,H=d['board']
assert (W,H)==(99.8,68), 'Fit sheet requires the 99.8 x 68 mm board.'
left_inset=4.35
right_inset=120.70-W-left_inset
assert abs(right_inset-16.55)<.001
heads=[d['bodies']['HEAD'+str(i)] for i in range(1,5)]
assert sorted((round((x+u)/2,3),round((y+v)/2,3)) for x,y,u,v in heads)==[(3.5,3.5),(3.5,64.5),(83.5,3.5),(83.5,64.5)]
assert len(checks)==13 and not json.loads((r/'port_check.json').read_text('utf8'))['issues']
lcd_left=26.21
ctp_left=lcd_left+20.50+50.73
# Count, X from panel left to tail left, tail width and extension past bottom.
tails={'J4':(40,lcd_left,20.50,48.95),'J5':(6,ctp_left,3.50,50.60)}
for ref,(_,left,width,_) in tails.items():
    p=next(item for item in d['ports'] if item['ref']==ref)
    target=left+width/2-left_inset
    assert abs(p['mouth'][0]-target)<.001 and p['face']=='N',(ref,p['mouth'],target)
    assert abs(p['mouth'][1]-(67.19 if ref=='J4' else 66.80))<.001 and not checks[ref]['blocked_by']
    assert abs(d['bodies'][ref][1]-(60.95 if ref=='J4' else 61.15))<.001
    a,_,b,_=checks[ref]['zone_mm']
    assert abs((a+b)/2-target)<.01, (ref,'Regenerate port_check.json')
for f,a in [('M','msyh.ttc'),('B','msyhbd.ttc')]:
    pdfmetrics.registerFont(TTFont(f,'C:/Windows/Fonts/'+a,subfontIndex=0))
c=Canvas(str(r/'fit.pdf'),pagesize=(297*mm,210*mm))
c.setTitle('StillFrame F  /  EP5006S-DCT  /  1:1 屏幕与主板对位')
ink='#132f3c'; light='#617784';teal='#027966';red='#b3461f';grey='#bdcecc';green='#e1f4ed'
blue='#315ba2';sky='#edf3ff'
def txt(x,y,t,n=8,color=ink,b=False,m='left'):
    c.setFont('B' if b else 'M',n)
    c.setFillColor(HexColor(color))
    getattr(c,dict(left='drawString',right='drawRightString',center='drawCentredString')[m])(x*mm,(210-y)*mm,t)
def pen(co,width=.18,d=False):
    c.setLineWidth(width*mm)
    c.setStrokeColor(HexColor(co))
    c.setDash(([1.4*mm,1.2*mm] if d else []))
def line(x,y,X,Y,co=ink,w=.17,d=False):
    pen(co,w,d);c.line(x*mm,(210-y)*mm,X*mm,(210-Y)*mm)
def box(x,y,w,h,co=ink,bg=None,d=False):
    pen(co,.18,d)
    if bg:c.setFillColor(HexColor(bg))
    c.rect(x*mm,(210-y-h)*mm,w*mm,h*mm,stroke=1,fill=int(bool(bg)))
def dot(x,y,r,co=red,fill=1):
    pen(co,.15);c.setFillColor(HexColor(co));c.circle(x*mm,(210-y)*mm,r*mm,stroke=1,fill=fill)
def dim(x,y,w,s):
    line(x,y,x+w,y,light)
    for a in [x,x+w]:line(a,y-1,a,y+1,light)
    txt(x+w/2,y-1.35,s,7,light,True,'center')
txt(14,14,'STILLFRAME    /    F      +      F1C200S',9,teal,True)
txt(14,24,'屏幕排线与板边接口对位图',17,ink,True)
txt(282,14,'机械复核     /     A4 横向     /     单位 mm',8,light,True,'right')
txt(282,23,'选择实际大小 100% 打印，关闭适应纸张。先核对下方的 50 mm 标尺。',9,ink,False,'right')
line(14,29,283,29,ink,.28)
txt(14,37,'01    屏幕正面',11,teal,True);txt(135.7,37,'正晶浩    /    EP5006S-DCT',8.5,light,True,'right')
txt(160,37,'02    主板元件面',11,teal,True);txt(282,37,'沿屏幕水平轴翻面，左右不变',8,light,True,'right')
x=15;y=49.1
dim(x,44.6,120.70,'120.70')
box(x,y,120.7,75.8)
txt(x+60.35,y+16,'5.0″    /    TFT    /    800 × 480',15,ink,True,'center')
txt(x+60.35,y+26,'外形 120.70 × 75.80     ·     厚 4.15 ± 0.10（不含胶）',9,light,False,'center')
txt(x+60.35,y+36,'两条排线的屏端 1 脚都在左侧，触点间距 0.50。',8,ink,False,'center')
txt(x+60.35,y+43,'虚线为尾端中心轴。仅示意端头，未画柔性段轮廓。',8,light,False,'center')
dim(x+36.46,y+62,62.73,'两尾端中心距  62.73')
for ref,(n,dx,w,dist) in tails.items():
    u=x+dx;v=y+75.8+dist
    lcd=ref=='J4'
    col=teal if lcd else blue
    cx=u+w/2
    txt(cx,y+54,'J4   显示  40P' if lcd else 'J5   触摸  6P',9,col,True,'center')
    line(cx,y+63,cx,v-(5 if lcd else 4),col,.16,True)
    # Show the hidden contacts of J5 as dashed outlines in front projection.
    h=5 if lcd else 4
    box(u,v-h,w,h,col,green if lcd else sky)
    for i in range(n):
        xx=u+.5+i*.5
        line(xx,v-(3.2 if lcd else 3.4),xx,v,red if i==0 else ink,.3,not lcd)
    dot(u+.5,v+1.2,.42)
    txt(cx,182,'正面露铜' if lcd else '背面露铜',8,col,True,'center')
# Numerical references sit between the two tails and outside the folding zone.
for i,(label,disp,touch) in enumerate([
        ('排线尺寸','J4','J5'),('左边距屏左','26.21','97.44'),('中心距屏左','36.46','99.19'),
        ('尾端宽度','20.50','3.50'),('伸出屏下沿','48.95','50.60'),('中心距板左','32.11','94.84')]):
    ty=133.5+i*6.5
    txt(58,ty,label,7.6,ink if i==0 else light,i==0)
    txt(91,ty,disp,8,teal,True,'right')
    txt(106,ty,touch,8,blue,True,'right')
    if i in (0,4):line(58,ty+1.8,106,ty+1.8,grey,.15)
txt(83,174,'红点标记屏端 1 脚',7.5,red,True,'center')
X,Y=165,53
dim(X,44.6,W,'99.80')
box(X-left_inset,Y-3.9,120.7,75.8,grey,None,True)
for rec in checks.values():
    a,b,A,B=rec['zone_mm']
    box(X+a,Y+68-B,A-a,B-b,grey,green)
box(X,Y,W,H)
for i in range(1,5):
    a,b,A,B=d['bodies']['HEAD'+str(i)]
    u=X+(a+A)/2;v=Y+68-(b+B)/2
    dot(u,v,2.75,grey,0);dot(u,v,1.35,ink,0)
    line(u-1,v,u+1,v,light);line(u,v-1,u,v+1,light)
for p in d['ports']:
    ref=p['ref']
    a,b,A,B=d['bodies'][ref]
    u=X+a;v=Y+68-B;w=A-a;h=B-b
    col=blue if ref=='J5' else teal
    box(u,v,w,h,col,'#ffffff')
    cx,cy=u+w/2,v+h/2
    if ref.startswith('SW'):
        if ref=='SW1':
            txt(cx,cy+6,ref,6.5,light,True,'center')
        else:
            line(X+W+3.5,cy,X+W+5.5,cy,light,.15)
            txt(X+W+6.4,cy+.85,ref,6.8,light,True)
    elif ref=='RT1':txt(cx,v+9,ref,6.5,light,True,'center')
    else:
        txt(cx,cy+.8,ref,6.5,col,True,'center')
        if ref in ['J4','J5']:
            cx=X+p['mouth'][0]
            n=tails[ref][0]
            for i in range(n):
                xx=cx+(i-(n-1)*.5)*.5
                line(xx,v+h-1.80,xx,v+h,red if i==0 else ink,.30)
            # The two socket numbers are printed in the same order as the
            # native board. The red contact on the left mates to panel pin 1.
            txt(cx-(n-1)*.25-.5,v+h+2.1,'1' if n==40 else '6',5.5,red,True,'center')
            txt(cx+(n-1)*.25+.5,v+h+2.1,'40' if n==40 else '1',5.5,ink,True,'center')
            caption=cx if n==40 else cx-3
            txt(caption,v+h+5,'40P  上接' if n==40 else '6P  下接',7,col,True,'center')
            txt(caption,v+h+9,'屏 1 → J4.1' if n==40 else '屏 1 → J5.6',7.2,red,True,'center')
        if ref=='J7':dot(cx-.5,v-1,.4)
txt(215,77,'PCB    /    99.8 × 68',12,ink,True,'center')
txt(215,83.5,'安装孔  4 × Ø2.70     ·     孔距  80 × 61',8,light,False,'center')
txt(215,89.5,'浅绿为操作预留区，外圈虚线为屏体投影。',7.5,light,False,'center')
txt(215,96.5,'J5 从左向右为 6、5、4、3、2、1 脚，对应屏端 1 至 6 脚。',8,blue,True,'center')
txt(215,102,'RST      VCC      GND      INT      SDA      SCL',7.5,blue,True,'center')
dim(X-left_inset,77,left_inset,'')
line(X-left_inset-3,77,X-left_inset,77,light,.15)
txt(X-left_inset-4,77.85,'4.35',7,light,True,'right')
dim(X+W,77,right_inset,'16.55')
txt(X-left_inset-4,82,'左侧内收',6.4,light,False,'right')
txt(X+W+right_inset/2,82,'右侧内收',6.4,light,False,'center')
txt(160,138,'03    折返后的接触面',11,teal,True)
txt(282,138,'侧视示意    /    非等比例',7.5,light,False,'right')
for i in range(2):
    x0=160+i*63
    col=blue if i else teal
    box(x0,142,59,22,col,sky if i else green)
    txt(x0+3,148.2,'J5  下接   /   C5691131' if i else 'J4   显示   /   上接',8.5,col,True)
    txt(x0+3,154.6,'触点朝向 PCB' if i else '触点背向 PCB',8.2,ink,True)
    txt(x0+3,160.4,'左端  J5.6  RST' if i else '左端  J4.1  LED−',7.6,ink)
    # Enlarged side sections. The red strip represents exposed copper.
    box(x0+36,157.2,19.5,1.6,ink,ink)
    txt(x0+46,162.5,'PCB',6,light,True,'center')
    box(x0+36,151,19.5,1.4,col,'#ffffff')
    level=152.7 if i else 150.7
    line(x0+48,level,x0+55.5,level,red,.65)
    txt(x0+45.75,148,'排线',6.7,col,True,'center')
for i,t in enumerate(['主板距屏左 4.35，距屏右 16.55。排线绕屏幕下沿折回，从图 02 上边插入。','J7 从板的下边侧插。1 脚接扬声器正端，2 脚接负端，两脚均不可接地。','实物试装时检查弯曲余量与插拔空间。避开触控芯片、补强片和锁扣。']):
    txt(160,170.5+i*6.1,t,8,ink if i<2 else red)
line(14,188,283,188,grey)
for i in range(51):line(15+i,197,15+i,197-(3 if i%10==0 else 1.8 if i%5==0 else .9),ink,.15)
line(15,197,65,197,ink,.2);txt(69,197,'50 mm',8,ink,True)
txt(282,197,'依据    正晶浩 EP5006S-DCT   第 4 页   总成图 v0.0   2023-04-20    /    主板布局 F    /    仅供装配核对',7.6,light,False,'right')
c.showPage();c.save()

