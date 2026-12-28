"""Placement and land patterns. All values in mm, counterclockwise from top, +Y up."""
from data import *
from collections import defaultdict
W,H=112,68
holes=[(3.5,3.5),(108.5,3.5),(3.5,64.5),(108.5,64.5)]
def rotate(x,y,ang):
    return [(x,y),(-y,x),(-x,-y),(y,-x)][(ang//90)%4]
# num, x, y, width, height, hole
def lands(fp):
    if fp=='QFN88':
        for k in range(4):
            for j in range(22):
                x,y=rotate(-4.95,4.2-.4*j,k*90)
                w,h=(.8,.2) if k%2==0 else (.2,.8)
                yield str(22*k+j+1),x,y,w,h,0
        yield '89',0,0,6.7,6.7,0
    elif fp=='SOT23-5':
        for i,(x,y) in enumerate([(-1.25,.95),(-1.25,0),(-1.25,-.95),(1.25,-.95),(1.25,.95)],1):
            yield str(i),x,y,1.1,.6,0
    elif fp.startswith('HDR'):
        n=int(fp[-1])
        for i in range(n):yield str(i+1),2.54*(i-(n-1)/2),0,1.7,1.7,1.0
    elif fp in ('FPC40','FPC6'):
        # HC-FPC recommended lands. 0.33 width within 0.35 +/- 0.05. Side tabs 1.95 from the outermost contact.
        n=int(fp[3:])
        for i in range(n):yield str(i+1),.5*i-.25*(n-1),-1.40,.33,1.80,0
        for i in range(2):yield str(n+1+i),(2*i-1)*(.25*(n-1)+1.95),.64,2.5,2.8,0
    elif fp=='SH2':
        for k,x in enumerate([-.5,.5],1):yield str(k),x,1.9375,.6,1.55,0
        for k,x in enumerate([1.8,-1.8],3):yield str(k),x,-1.9375,1.2,1.8,0
    elif fp=='SOT23':
        for i,(x,y) in enumerate([(1,-.95),(1,.95),(-1,0)],1):yield str(i),x,y,1.0,.65,0
    elif fp=='X3225':
        for i,(x,y) in enumerate([(-1,-.8),(1,-.8),(1,.8),(-1,.8)],1):
            yield str(i),x,y,1.35,1.1,0
    elif fp=='TF01A':
        for i in range(9):yield str(i+1),2.25-1.1*i,5.30,.7,1.6,0
        yield '10',-7.75,4.3,1.2,1.5,0
        yield '11',-7.75,-5.3,1.2,2.2,0
        yield '12',7.75,-5.3,1.2,2.2,0
        yield '13',6.85,4.3,1.6,1.5,0
    elif fp not in ('R0603','C0603','LED0603','C0805','L3030','SW-SMD'):
        for mod in modules:
            rows=list(mod.lands(fp) or [])
            if rows:
                for row in rows:yield (str(row[0]),*row[1:])
                return
        raise ValueError(fp)
    else:
        # 1608 hand solder pattern. Extended outer toes and rectangular lands.
        pitch,w,h={'R0603':(1.825,.975,.95),'C0603':(1.725,1.075,.95),'LED0603':(1.6,.85,.95),'C0805':(2.05,1.05,1.4),'L3030':(2.4,1.10,3.2),'SW-SMD':(4.37,1.23,1.86)}[fp]
        for i in range(2): yield str(i+1),(i-.5)*pitch,0,w,h,0
place={}
def at(ref,x,y,a=0):
    assert ref not in place and ref in parts,ref
    place[ref]=(x,y,a%360)
at('U1',26,19)
at('Y1',34.5,15.45)
at('C35',33.4,13.45,180);at('C36',35.4,13.45)
at('C13',32,14.05,-90)
at('R10',33.65,19.35)
for i,y in enumerate([23.0,13.1]):
    x=8.0
    at('U%d'%(2+i),x,y)
    at('C%d'%(1+3*i),x+3.65,y-.95,0)
    at('L%d'%(1+i),x-1.45,y-3.35)
    at('C%d'%(2+3*i),x+2.45,y-3.4,0)
    at('R%d'%(1+2*i),x+3.2,y+.9,180)
    at('R%d'%(2+2*i),x+1.25,y+2.25,180)
    at('C%d'%(3+3*i),x+3.2,y+1.95,180)
for i,(x,y) in enumerate([(17.8,6.9),(14,30.75)]):
    at('U%d'%(4+i),x,y)
    at('C%d'%(7+2*i),x-2.75,y+.5,-90)
    at('C%d'%(8+2*i),x+2.8,y+.3,-90)
at('C11',19.15,20.65,180)
at('C12',19.25,16.55,180)
at('C14',31.6,25.45,90)
at('C15',28.45,25.9,90)
at('C16',19.25,14.75,180)
at('C17',26.65,12.05,-90)
at('C18',30,26.1,90)
for i,(x,y,a) in enumerate([(23.25,12.15,-90),(24.35,12.0,-90),(25.65,12.05,-90),(27.65,12.05,-90)]):
    at('C%d'%(19+i),x,y,a)
at('C23',24.4,26.15,90)
at('C24',16.55,14.75,180)
at('C25',22.1,10.95,-90)
at('C26',23.9,30.55,180)
at('C27',18.4,22.45,180)
at('C28',23.3,26.25,90)
at('C29',21.65,26.25,90)
at('R5',20.25,26.3,90)
at('C30',24.55,9.85)
at('C31',26.55,9.85,0)
at('R6',24.55,8.7)
at('R7',26.55,8.7,0)
at('C32',27.25,28.45,90);at('C33',25.65,28.45,90)
at('C34',26.45,25.75,0)
at('C37',32.5,28,0);at('R8',29.55,28.6);at('R9',30.6,30.35,90)
# Core cluster, shifted as a group with the clock and local bypass network.
for ref,(x,y,a) in list(place.items()):
    place[ref]=(round(x+13,5),round(y+8.5,5),a)
for ref in ['U2','U3','L1','L2','R1','R2','R3','R4','C1','C2','C3','C4','C5','C6']:
    x,y,a=place[ref];place[ref]=(x-4.2,y+.9,a)
at('J2',54,9.5)
for i,x in enumerate([56.25,55.15,54.05,49.65,48.55],11): at('R'+str(i),x,17.15,270)
at('C39',52.6,16.65,180)
at('C38',52.05,18.95,180)
at('J3',36.4,2.2)
at('J4',32.11,63.25)
at('J5',94.84,63.85)
at('SW1',68,64.6)
at('D1',99,3.5,180);at('R18',99,5.3)
at('R19',33.7,21.52,180);at('R20',37.85,59.70)
at('C40',24.34,58.2);at('C41',24.34,59.75,180)
at('C42',94.56,58.95);at('C43',94.56,60.45,180)
at('R21',92.31,60.45)
at('R16',44.65,18.25,270);at('R17',45.95,18.25,270)
for mod in modules:mod.locate(at)
# Keep backlight converter parts together alongside pins K/A of the panel.
for ref in ('U8','C70','C71','C72','R72','R73','L3','D10'):
    x,y,a=place[ref];place[ref]=(round(x+3.7,5),round(y+4.5,5),a)
# Final hand-solder arrangement, coordinates from the lower left, positive CCW.
for ref,xyz in json.loads(Path(__file__).with_name('handplace.json').read_text('utf8')).items():
    assert ref in place
    place[ref]=tuple(xyz)
assert set(parts)==set(place),set(parts)-set(place)
pads={};nets=defaultdict(list)
for ref,(x,y,a) in place.items():
    p=parts[ref]
    for n,s,t,w,h,dr in lands(p['fp']):
        X,Y=rotate(s,t,a)
        if a%180:w,h=h,w
        key=ref+'.'+n
        while key in pads:key+='_'
        net=p['pins'][n]
        pads[key]=(round(x+X,5),round(y+Y,5),w,h,dr,net)
        if net:nets[net].append(key)
if __name__=='__main__':
    import itertools,math
    for u,v in itertools.combinations(pads,2):
        x,y,w,h,*_=pads[u];X,Y,Wd,Ht,*_=pads[v]
        d=math.hypot(max(0,abs(x-X)-(w+Wd)/2),max(0,abs(y-Y)-(h+Ht)/2))
        if d<.17:print(u,v,round(d,3))
    print('Nets',len(nets),'Pads',len(pads))






