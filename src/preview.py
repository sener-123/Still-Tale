"""StillFrame F placement review.
Usage: py -X utf8 Frame-F/src/preview.py PCB.epcb2 output_dir
Read the saved JLCEDA Pro file for geometry, mapping and pad nets. Nominal
package bodies and reference annotations are for assembly review only.
"""
import base64
from collections import defaultdict
from functools import lru_cache
import io
import json
import math
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".work/packages"))
from PIL import Image, ImageDraw, ImageFont
from data import parts
from layout import pad_dimensions
import vendor

MM = .0254
PAPER, INK, MUTED, RULE = "#f4f5f0", "#102f38", "#4e666b", "#c3d2cd"
TEAL, MASK, PAD, EDGE = "#007663", "#133b40", "#e9c388", "#947b50"
MINT, AMBER, CORAL, SKY = "#68e0b8", "#ffd583", "#ff9c80", "#87cde9"
FONTBASE = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
FONTFILES = {"zh":"msyh.ttc", "bold":"msyhbd.ttc", "en":"segoeui.ttf",
             "strong":"segoeuib.ttf", "mono":"consola.ttf", "code":"consolab.ttf"}

@lru_cache(maxsize=None)
def font(size, face="zh"):
    f = FONTBASE / FONTFILES[face]
    if not f.exists():
        f = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
    return ImageFont.truetype(str(f), round(size))

def paths(value):
    """Yield a list of (x, y) pairs per closed path. Circular arcs use signed degrees."""
    if not value: return
    if isinstance(value[0], list):
        for sub in value: yield from paths(sub)
        return
    if value[0] == "R":
        x, y, w, h = value[1:5]
        yield [(x,y), (x+w,y), (x+w,y-h), (x,y-h)]
        return
    if value[0] == "CIRCLE":
        x,y,r = value[1:4]
        yield [(x + r*math.cos(a/32*math.pi), y + r*math.sin(a/32*math.pi)) for a in range(64)]
        return
    pts = [tuple(value[:2])]
    i, op = 2, "L"
    while i < len(value):
        if isinstance(value[i],str):
            op = value[i]
            i += 1
            if op in ("Z","CLOSE"): break
        if op == "L":
            pts.append(tuple(value[i:i+2]))
            i += 2
        elif op == "ARC":
            sweep,ex,ey = value[i:i+3]
            i += 3
            sx,sy = pts[-1]
            a = math.radians(sweep)
            if abs(a) > .000001:
                k = .5/math.tan(a/2)
                cx,cy = (ex+sx)/2-(ey-sy)*k, (ey+sy)/2+(ex-sx)*k
                n = max(2, math.ceil(abs(sweep)/7.5))
                for j in range(1,n):
                    c,s = math.cos(j*a/n),math.sin(j*a/n)
                    pts.append((cx+c*(sx-cx)-s*(sy-cy),cy+s*(sx-cx)+c*(sy-cy)))
            pts.append((ex,ey))
        else:
            raise ValueError(f"Unsupported path operation {op}")
    yield pts

def read_doc(src):
    docs = {}
    for raw in Path(src).read_text(encoding="utf-8-sig").splitlines():
        if not raw.strip(): continue
        left,right = raw.strip().split("||",1)
        right = right.removesuffix("|")
        key = json.loads(left)
        typ = key["type"]
        data = json.loads(right) if right else None
        if typ=="DOCHEAD":
            doc = docs.setdefault((data["docType"],data["uuid"]),defaultdict(dict))
        elif data is None:
            doc[typ].pop(key["id"],None)
        else:
            doc[typ][key["id"]] = data
    selected = [d for (t,_),d in docs.items() if t=="PCB"]
    if len(selected)!=1: raise ValueError("Need one PCB document")
    pcb = selected[0]
    attrs,netmap = defaultdict(dict),{}
    for a in pcb["ATTR"].values():
        attrs[a["parentId"]][a["key"]]=a["value"]
    for key,v in pcb["PAD_NET"].items():
        _,owner,num,*pad = json.loads(key)
        netmap[owner,str(num),pad[0] if pad else ""] = v["padNet"] or ""
        netmap[owner,str(num),None] = v["padNet"] or ""
    outline = [p for p in pcb["POLY"].values() if p["layerId"]==11]
    pts = [pt for p in outline for ring in paths(p["path"]) for pt in ring]
    if not pts:
        pts = [(p[k+"X"],p[k+"Y"]) for p in pcb["LINE"].values() if p["layerId"]==11 for k in ("start","end")]
    left, bottom = map(min,zip(*pts))
    right, top = map(max,zip(*pts))
    w,h = (right-left)*MM,(top-bottom)*MM
    def xy(x,y): return round((x-left)*MM,5),round((top-y)*MM,5)
    def rot(x,y,x0,y0,ang):
        c,s = math.cos(math.radians(ang)),math.sin(math.radians(ang))
        return xy(x0+x*c-y*s,y0+x*s+y*c)
    # Never silently hide a routing change by producing a placement-only picture.
    if any(pcb[k] for k in ("VIA","POUR","POURED")) or any(
            item.get("layerId") in (1,2) for k in ("LINE","ARC","POLY","FILL") for item in pcb[k].values()):
        raise ValueError("Expected a placement-only PCB without routed copper, vias or pours.")
    board = dict(w=round(w,5),h=round(h,5),components={},pads=[],
                 # Space around the assembly view is annotated, never included in board dimensions.
                 margin=dict(left=6,top=5,right=1,bottom=5))
    def pad_record(p,owner="",ref="",idx="",x0=0,y0=0,ang=0):
        n = str(p.get("num") or "")
        net = netmap.get((owner,n,idx),netmap.get((owner,n,None),p.get("netName","")))
        shape = p["defaultPad"]
        hole = p.get("hole") or {}
        pw,ph = (v*MM for v in pad_dimensions(shape))
        if (ang+p.get("padAngle",0))%180==90: pw,ph=ph,pw
        center = rot(p["centerX"],p["centerY"],x0,y0,ang)
        drill = max(hole.get("width",0),hole.get("height",0),hole.get("diameter",0))*MM
        plated = p.get("plated",True)
        if not plated and not drill: drill=min(pw,ph)
        hole_w=hole.get("width",0)*MM or drill
        hole_h=hole.get("height",0)*MM or drill
        if (ang+p.get("padAngle",0)+p.get("relativeAngle",0))%180==90:
            hole_w,hole_h=hole_h,hole_w
        item = dict(ref=ref if plated else "",ownerRef=ref,holeW=hole_w,holeH=hole_h,num=n,x=center[0],y=center[1],w=pw,h=ph,
                    oval=shape["padType"] in ("ELLIPSE","OVAL","ROUND"),hole=drill,
                    plated=plated,net=net,layer=p["layerId"],shape=shape["padType"])
        if shape["padType"]=="POLYGON":
            ring,=paths(shape["path"])
            item["polygon"]=[rot(u,v,x0,y0,ang) for u,v in ring]
        board["pads"].append(item)
        return item
    for owner,c in pcb["COMPONENT"].items():
        info = attrs[owner]
        ref = info["Designator"]
        x,y = xy(c["x"],c["y"])
        ang = c.get("angle",0)
        if c["layerId"]!=1 or ang%90: raise ValueError("StillFrame viewer requires orthogonal top components")
        footprint = docs["FOOTPRINT",info["Footprint"]]
        devices = [pad_record(p,owner,ref,k,c["x"],c["y"],ang) for k,p in footprint["PAD"].items()]
        # Native locator holes are multilayer circular cut-outs inside the footprint.
        for fill in footprint["FILL"].values():
            if fill["layerId"]!=12: continue
            rings=fill["path"]
            if not isinstance(rings[0],list):rings=[rings]
            for command,px,py,r in rings:
                assert command=="CIRCLE"
                disk=dict(padType="ELLIPSE",width=2*r,height=2*r)
                pad_record(dict(defaultPad=disk,centerX=px,centerY=py,plated=False,layerId=12),
                           owner,ref,"",c["x"],c["y"],ang)
        part = parts.get(ref,{})
        fp = part.get("fp","")
        ext = pad_box(devices)
        origin=(x,y)
        body = {"QFN88":(10,10),"SOT23-5":(1.6,2.9),"SOT23":(1.32,2.9),"SOD123":(2.7,1.6),
                "L3030":(3,3),"X3225":(3.2,2.5),"R0603":(1.6,.8),
                "C0603":(1.6,.8),"LED0603":(1.6,.8),"C0805":(2,1.25),"SW-SMD":(3.9,2.93),
                "SO8RTC":(4.9,3.9),"BS1220":(18.9,15.4),
                "SOT23RTC":(1.32,2.9),"X3215":(3.2,1.5),"AUDIO8":(4.9,3.9),
                "PPTC1206":(3.2,1.6),"BLDBV":(1.65,2.95),"ESD6":(2.95,1.65),
                "BL4040":(4,4),"BLSMA":(4.5,2.8),"C1206":(3.2,1.6),"LDR5":(5,5)}.get(fp)
        if fp.startswith("HDR"):
            x,y=(ext[0]+ext[2])/2,(ext[1]+ext[3])/2
            bw,bh=ext[2]-ext[0]+.75,ext[3]-ext[1]+.75
        else:
            dx,dy=0,0
            if fp.startswith("FPC"):
                body=(25.6,5.8) if fp=="FPC40" else (8.6,5.2)
                dy=-1.49 if fp=="FPC40" else -1.20
            elif fp=="TF01A":
                body=(14.75,14.5)
                dy=(4.80-9.70)/2
            elif fp=="SH2":
                body=(4,4.25)
                dy=(1.6125-2.6375)/2
            elif fp=="TYPEC31":
                body=(9.2,8.01)
                dy=(2.79-5.22)/2
            if not body:raise ValueError(fp)
            bw,bh=body
            x,y=rot(dx/MM,dy/MM,c["x"],c["y"],ang)
            if ang%180: bw,bh=bh,bw
        body=(min(x-bw/2,ext[0]),min(y-bh/2,ext[1]),max(x+bw/2,ext[2]),max(y+bh/2,ext[3]))
        board["components"][ref] = dict(x=x,y=y,w=bw,h=bh,ext=ext,body=body,fp=fp,origin=origin,angle=ang,
                        value=part.get("value",info.get("Value",ref)),mpn=part.get("mpn",""),
                        names=vendor.names(ref),lcsc=part.get("lcsc",""),footprintName=footprint["META"]["META"]["title"])
    for p in pcb["PAD"].values(): pad_record(p)
    board["guide"]=dict(J4="EP5006S-DCT · 40 针液晶屏",J5="GT911 · 6 针抽屉式触摸排线座",
                        U8="TPS61165 背光驱动",RT1="GL5528 环境光检测",U1="F1C200S 主控",
                        J2="TF 卡座 · 启动与照片存储",J1="USB-C 电源与数据",U6="PCF8563T 实时时钟",
                        BT1="CR1220 时钟电池",U7="8002A 单声道功放",J7="SH 1.0 mm 扬声器输出",
                        J6="UART2 无线模块预留",J3="UART0 调试",SW2="待机",SW3="上一张",
                        SW4="下一张",SW5="菜单",SW1="硬复位",D1="运行指示灯")
    if set(parts)!=set(board["components"]):
        raise ValueError("The StillFrame F component list does not match this PCB")
    return board

def pad_box(pads):
    return (min(p["x"]-p["w"]/2 for p in pads),min(p["y"]-p["h"]/2 for p in pads),
            max(p["x"]+p["w"]/2 for p in pads),max(p["y"]+p["h"]/2 for p in pads))

def box(x,y,w,h): return x-w/2,y-h/2,x+w/2,y+h/2

def overlaps(a,b,g=0):
    return a[2]+g>b[0] and a[0]-g<b[2] and a[3]+g>b[1] and a[1]-g<b[3]

def labels(board):
    """Assign short, unobstructed leaders. Fall back to printing on the package in dense blocks."""
    W,H = board["w"],board["h"]
    comp = board["components"]
    fixed,placed,leaders,opts = {},[],[],{}
    for name,p in comp.items():
        b,e = box(p["x"],p["y"],p["w"],p["h"]),p["ext"]
        fixed[name]=(min(b[0],e[0]),min(b[1],e[1]),max(b[2],e[2]),max(b[3],e[3]))
    for i,p in enumerate(board["pads"]):
        if not p["ref"]: fixed["hole"+str(i)]=box(p["x"],p["y"],p["hole"],p["hole"])

    for name in ("J4","J5"):
        x,y,w=comp[name]["x"],comp[name]["y"],comp[name]["w"]
        fixed["tail"+name]=(x-w/2,0,x+w/2,y)
    for ref,p in comp.items():
        if p["fp"] not in ("R0603","C0603","C0805","C1206","LED0603"): continue
        x,y = p["x"],p["y"]
        w,h = .49*len(ref)+.16,.91
        candidates = []
        for k in range(24):
            dx,dy=math.cos(k*math.pi/12),math.sin(k*math.pi/12)
            for step in (.0,.42,.86,1.36,1.93,2.55,3.25):
                bb=fixed[ref]
                hx=max(abs(bb[0]-x),abs(bb[2]-x))
                hy=max(abs(bb[1]-y),abs(bb[3]-y))
                dist=min((hx+w/2+.18)/(abs(dx)+1e-6),(hy+h/2+.18)/(abs(dy)+1e-6))+step
                X,Y=x+dist*dx,y+dist*dy
                b=box(X,Y,w,h)
                if b[0]<.16 or b[1]<.16 or b[2]>W-.16 or b[3]>H-.16: continue
                if any(overlaps(b,q,.09) for q in fixed.values()): continue
                start=min(hx/(abs(dx)+1e-6),hy/(abs(dy)+1e-6))
                end=dist-min(w/2/(abs(dx)+1e-6),h/2/(abs(dy)+1e-6))
                seg=(x+dx*start,y+dy*start,x+dx*end,y+dy*end)
                keel=(min(seg[0],seg[2]),min(seg[1],seg[3]),max(seg[0],seg[2]),max(seg[1],seg[3]))
                if any(overlaps(keel,q,.025) for name,q in fixed.items() if name!=ref): continue
                score=step+.36*(k%6!=0)+.10*dist+.25*(k%3!=0)
                candidates.append((score,b,seg,keel))
        opts[ref]=sorted(candidates)
    result={}
    for ref in sorted(opts,key=lambda r:(r not in board["guide"],len(opts[r]),r)):
        for _,b,seg,q in opts[ref]:
            if any(overlaps(b,prev,.04) or overlaps(q,prev,.04) for prev in placed+leaders): continue
            result[ref]=(b,seg)
            placed.append(b)
            leaders.append(q)
            break
    return result


class BoardImage:
    def __init__(self,board,scale=44):
        self.b,self.sc=board,scale
        self.w,self.h=board["w"],board["h"]
        self.left=self.top=0
        self.img=Image.new("RGB",(round(self.w*scale),round(self.h*scale)),MASK)
        self.d=ImageDraw.Draw(self.img)
        self.pad1={p["ref"]:p for p in board["pads"] if p["num"]=="1"}
        self.render()
    def xy(self,x,y):
        return round((self.left+x)*self.sc),round((self.top+y)*self.sc)
    def rect(self,x,y,w,h,color,outline=None,r=.04,lw=.04,oval=False):
        a,b=self.xy(x-w/2,y-h/2)
        c,d=self.xy(x+w/2,y+h/2)
        bb=(min(a,c),b,max(a,c),d)
        kwargs=dict(fill=color,outline=outline,width=max(1,round(lw*self.sc)))
        if oval:
            self.d.ellipse(bb,**kwargs)
        else:
            self.d.rounded_rectangle(bb,radius=round(r*self.sc),**kwargs)
    def dot(self,x,y,d,color):
        self.rect(x,y,d,d,color,oval=True)
    def line(self,a,b,color,width):
        w=max(1,round(self.sc*width))
        self.d.line([self.xy(*a),self.xy(*b)],fill=color,width=w)
        if w>2:
            self.dot(*a,width,color)
            self.dot(*b,width,color)
    def text(self,x,y,s,size,color=PAPER,face="code",stroke=0,vert=False):
        f=font(round(self.sc*size),face)
        outline=round(stroke*self.sc)
        if vert:
            tile=Image.new("RGBA",(round(f.getlength(s)+2*outline+10),round(self.sc*size*1.7+2*outline+10)))
            tt=ImageDraw.Draw(tile)
            tt.text((tile.width/2,tile.height/2),s,fill=color,font=f,anchor="mm",stroke_width=outline,stroke_fill=MASK)
            tile=tile.transpose(Image.Transpose.ROTATE_90)
            a,b=self.xy(x,y)
            self.img.paste(tile,(a-tile.width//2,b-tile.height//2),tile)
        else:
            self.d.text(self.xy(x,y),s,font=f,fill=color,anchor="mm",stroke_width=outline,stroke_fill=MASK)

    def render(self):
        for p in self.b["pads"]:
            x,y=p["x"],p["y"]
            if p["plated"]:
                if p.get("polygon"):self.d.polygon([self.xy(*pt) for pt in p["polygon"]],fill=PAD)
                elif p["shape"]=="OVAL":self.rect(x,y,p["w"],p["h"],PAD,r=min(p["w"],p["h"])/2)
                else:self.rect(x,y,p["w"],p["h"],PAD,r=0,oval=p["oval"])
                if p["hole"]:
                    self.rect(x,y,p["holeW"],p["holeH"],"#061b22",r=min(p["holeW"],p["holeH"])/2)
            elif p["hole"]:
                self.dot(x,y,p["hole"]+.15,"#476571")
                self.dot(x,y,p["hole"],PAPER)
        self.rect(self.w/2,self.h/2,self.w-.04,self.h-.04,None,EDGE,.0,.08)

    def pin(self,ref,u):
        p=self.pad1.get(ref)
        if not p: return
        x,y=u["x"],u["y"]
        size=.36 if ref=="U1" else .20
        X=x+math.copysign(u["w"]/2-size*1.15,p["x"]-x)
        Y=y+math.copysign(u["h"]/2-size*1.15,p["y"]-y)
        self.dot(X,Y,size,"#fff4a6")

    def arrow(self,x,y,dx,dy,col):
        """Socket direction marker in the white margin. Unit vector points outwards."""
        self.line((x-dx*3.05,y-dy*3.05),(x,y),col,.23)
        for side in (-1,1):
            self.line((x,y),(x-dx+dy*side*.86,y-dy-dx*side*.86),col,.23)

    def fpc(self,ref,u):
        x,y,w,h=u["x"],u["y"],u["w"],u["h"]
        n=int(u["fp"][3:])
        first=self.pad1[ref]["x"]
        last=next(p["x"] for p in self.b["pads"] if p["ref"]==ref and p["num"]==str(n))
        self.rect(x,y,w,h,"#d6e0d8","#b8c8c1",.23,.08)
        self.rect(x,y-.24,w-.97,h-1.34,"#112930",MINT,.15,.09)
        self.rect(x,y-1.50,w-1.51,.48,"#263c46",r=.09)
        for i in range(n):
            self.rect(min(first,last)+i*.5,y-1.56,.22,.54,"#e8c485",r=.04)
        self.text(x,y+.29,"J4    LCD    /    40P" if ref=="J4" else "J5  TP 6P",
                  1.65 if ref=="J4" else 1.18,MINT)
        mark=y+(2.31 if n==40 else 2.05)
        self.dot(first,mark,.56,"#c6352b")
        self.text(first+(-.75 if first<last else .75),mark,"1",.92,INK)
        self.text(last+(.30 if first<last else -.30),mark,str(n),.92,INK)
        if n==40:self.text(x,mark,"0.50 mm",.85,INK)
        self.arrow(x,-3.73,0,-1,TEAL)
        self.text(x-2.08,-2.20,"TP" if ref=="J5" else "LCD",1.36,TEAL)
        self.text(x+2.12,-2.20,f"{n}P",1.36,TEAL)

    def tf(self,u):
        x,y,w,h=u["x"],u["y"],u["w"],u["h"]
        inlet=u["origin"][0]-.95
        self.rect(x,y,w,h,"#506772","#bfd4db",.31,.09)
        self.rect(x,y-.16,w-.56,h-.82,"#adc6cd",r=.24)
        self.rect(x,y-.61,w-1.17,h-2.20,"#c6d8d9","#879fa7",.15,.07)
        for side in (-1,1):
            self.rect(x+side*(w/2-.75),y-.81,.31,h-5.2,"#596f7b",r=.1)
            self.rect(x+side*4.72,y-4.19,1.28,1.97,"#819da6",r=.2)
            self.rect(x+side*4.72,y-4.39,1.11,1.22,"#395564",r=.16)
        self.text(x,y-3.60,"J2",1.81,INK)
        self.text(x,y-.81,"microSD",1.96,INK,"strong")
        self.text(x,y+1.55,"SH-TF-01A",.96,"#345767")
        self.rect(inlet,y+h/2-1.47,11.33,2.83,"#829aa3",r=.15)
        self.rect(inlet,y+h/2-.77,11.24,1.56,"#122e37",r=.12)
        self.rect(inlet,y+h/2-2.64,5.9,1.55,"#a9bdc5",r=.24)
        self.arrow(inlet,self.h+4.02,0,1,TEAL)
        self.text(inlet-2.9,self.h+2.39,"TF",1.54,TEAL)
        self.text(inlet+3.37,self.h+2.39,"CARD",1.54,TEAL)

    def speaker(self,u):
        x,y,w,h=u["x"],u["y"],u["w"],u["h"]
        self.rect(x,y,w,h,"#e9e9db","#aababc",.12,.07)
        self.rect(x,y+.86,w-.68,h*.47,"#5b6c74",r=.13)
        for i,d in enumerate((-.5,.5)):
            self.rect(x+d,y+.98,.32,1.21,"#efc78b",r=.05)
            self.text(x+d,y-.78,"+" if i==0 else "−",1.04,INK)
        self.dot(x-1.38,y-1.57,.42,"#c6352b")
        self.arrow(x,self.h+4.01,0,1,"#993f34")
        self.text(x-2.8,self.h+2.39,"1 +",1.42,"#993f34")
        self.text(x+2.8,self.h+2.39,"2 −",1.42,"#993f34")
    def annotation(self,ref,x,y,msg,size,color=PAPER):
        self.text(x,y,msg,size,color)
        self.b["labels"][ref]=box(x,y,len(msg)*.55*size,size)

    def populate(self):
        self.img=Image.blend(self.img,Image.new("RGB",self.img.size,MASK),.17)
        self.d=ImageDraw.Draw(self.img)
        for p in self.b["pads"]:
            if not p["plated"] and p["hole"]: self.dot(p["x"],p["y"],p["hole"],PAPER)
        labs=labels(self.b)
        self.b["labels"]={k:v[0] for k,v in labs.items()}
        margin=self.b["margin"]
        self.left,self.top=margin["left"],margin["top"]
        wider=Image.new("RGB",(self.img.width+(self.left+margin["right"])*self.sc,
                               self.img.height+(self.top+margin["bottom"])*self.sc),PAPER)
        wider.paste(self.img,self.xy(0,0))
        self.img=wider
        self.d=ImageDraw.Draw(self.img)
        for ref,u in self.b["components"].items():
            x,y,w,h,fp=u["x"],u["y"],u["w"],u["h"],u["fp"]
            if fp.startswith("HDR"):
                self.rect(x,y,w,h,"#16232a","#819392",.18,.05)
                for p in self.b["pads"]:
                    if p["ref"]!=ref: continue
                    X,Y=p["x"],p["y"]
                    if p["num"]=="1":
                        self.rect(X,Y,1.77,1.77,"#ffd066",r=.1)
                    else:
                        self.dot(X,Y,1.65,"#dfceb0")
                    self.dot(X,Y,1.06,"#102731")
                    self.text(X,Y,p["num"],.77)
                    if ref in ("J3","J6"):
                        name={"UART_TX":"TX","UART_RX":"RX","UART2_TX":"TX2","UART2_RX":"RX2"}.get(p["net"],p["net"].removeprefix("V"))
                        self.text(X,self.h+2.39,name,1.03,TEAL)
                if ref=="J3":self.annotation(ref,x,y-3,"J3  UART0",1.20,SKY)
                if ref=="J6":self.annotation(ref,x+6.05,y-3.42,"J6  UART2",1.20,SKY)
            elif fp=="SH2":
                self.speaker(u)
                self.annotation(ref,x,y-4.1,"J7  SPK",1.18,CORAL)
            elif fp.startswith("FPC"):
                self.fpc(ref,u)
            elif fp=="TYPEC31":
                self.rect(x,y,w,h,"#8ba6ac","#c2d6d7",.37,.08)
                self.rect(x,y,w-.7,h-1.05,"#c4d2cf",None,.30)
                self.rect(x-w/2+.43,y,.4,h-.6,"#4b6874")
                self.text(x,y-.95,"J1",1.54,INK)
                self.text(x,y+.82,"USB-C",1.42,INK)
                self.arrow(-5.04,y,-1,0,TEAL)
            elif fp=="LDR5":
                self.rect(x,y,w,h,"#f1d7ae","#f9edcb",lw=.18,oval=True)
                for i in range(4):
                    self.rect(x+(i-1.5)*.76,y,.33,3.56,"#a05239",r=.13)
                    if i!=3:self.rect(x+(i-1)*.76,y+(-1)**i*1.62,.94,.32,"#a05239")
                self.annotation(ref,x,y+4,"RT1   LIGHT",1.15,MINT)
            elif fp=="BS1220":
                self.rect(x,y,w-1.7,h-.38,"#24323d","#9badae",3.5,.12)
                self.rect(x,y,13.8,13.8,"#b7c5cc","#81979f",lw=.35,oval=True)
                self.rect(x,y,12.5,12.5,None,"#e6edeb",lw=.128,oval=True)
                self.text(x,y-3,"+",2.54,INK)
                self.text(x,y-.54,ref,1.67,INK)
                self.text(x,y+1.55,"CR1220",1.76,INK)
                self.text(x,y+3.44,"RTC",.97,INK)
            elif fp in ("SO8RTC","AUDIO8"):
                col=CORAL if fp=="AUDIO8" else SKY
                self.rect(x,y,w,h,"#17212c",col,.13,.08)
                self.text(x,y-.53,ref,1.30,col)
                self.text(x,y+.63,"8002A" if fp=="AUDIO8" else "RTC",.93)
                self.pin(ref,u)
            elif fp=="QFN88":
                self.rect(x,y,w-.10,h-.10,"#18222d","#677981",.23,.075)
                self.rect(x,y,w-.40,h-.40,"#202c39",None,.15)
                self.text(x,y-1.73,ref,1.22,"#f5d98e")
                self.text(x,y+.02,u["value"],1.46,PAPER,"strong")
                self.text(x,y+1.56,"QFN 88    /    EP",.63,"#96afb5","mono")
                self.pin(ref,u)
            elif fp=="TF01A":
                self.tf(u)
            elif fp=="SW-SMD":
                color=AMBER if ref!="SW1" else "#c3d3d4"
                self.rect(x,y,w,h,"#879fa5",color,.29,.11)
                self.dot(x,y,2.75,"#102a36")
                self.text(x,y,ref,1.12,color)
                self.annotation(ref,x,y+(3.45 if ref=="SW1" else -4.30),u["value"],1.18,color)
            elif fp in ("BLSMA","PPTC1206"):
                self.rect(x,y,w,h,"#152732" if fp=="BLSMA" else "#35555c",AMBER,.13,.07)
                if fp=="BLSMA":
                    q=self.pad1[ref]
                    self.rect(x+math.copysign(w*.33,q["x"]-x),y,.28,h-.1,AMBER)
                self.text(x,y,ref,1.16)
            elif fp in ("SOT23-5","SOT23","SOT23RTC","ESD6","BLDBV"):
                color=MINT if ref=="U8" else "#c7d7d4"
                self.rect(x,y,w,h,"#17212c",color,.11,.062)
                self.text(x,y,ref,.99,color,"code",vert=w<h and min(w,h)<1.5)
                self.pin(ref,u)
            elif fp in ("L3030","BL4040"):

                self.rect(x,y,w,h,"#3c4b57","#939e9f",.32,.065)
                self.text(x,y,ref,1.11)
            elif fp in ("X3225","X3215"):
                self.rect(x,y,w,h,"#a2b5b7","#e4dcbc",.35,.08)
                self.text(x,y,ref,1,INK)
                if fp=="X3225":self.pin(ref,u)
            else:
                vert=w<h
                shade={"C":"#e1ad73","D":"#8ce99f","R":"#233139"}.get(ref[0],"#627d88")
                self.rect(x,y,w,h,shade,"#978f7b" if ref[0]=="C" else "#a6bdbe",.045,.034)
                if ref[0]=="D" and ref in self.pad1:
                    p=self.pad1[ref]
                    self.rect(x+(p["x"]-x)*.73,y+(p["y"]-y)*.73,
                              .14 if not vert else w,.14 if vert else h,"#164334",r=0)
                if ref not in labs:
                    size=min(.70,min(w,h)*.98,max(w,h)/(.56*len(ref)+.12))
                    self.text(x,y,ref,size,INK if ref[0] in "CD" else PAPER,vert=vert)
        for ref,(b,leader) in labs.items():
            a,c=leader[:2],leader[2:]
            if math.dist(a,c)>.10:
                self.line(a,c,MASK,.125)
                self.line(a,c,"#d0e4de",.049)
                self.dot(*a,.115,"#d0e4de")
            color={"D1":AMBER}.get(ref,"#f3f8f4")
            self.text((b[0]+b[2])/2,(b[1]+b[3])/2,ref,.83,color,stroke=.075)
        missing=set(self.b["components"])-set(labs)
        print("Small labels on bodies:",sorted(k for k in missing if k[0] in "CR" and k[1:].isdigit()))

        # Assembly-only typography, never added to the fabrication artwork.
        self.text(18,59.2,"STILLTALE",2.1,"#b6ded4","strong")
        self.text(18,62.4,"F1C200S    /    REV F",1.09,"#82b9b5")
        self.text(50.8,18,"800 × 480",2.1,"#b6ded4","strong")
        self.text(50.8,21,"RGB666    /    GT911",1.09,MINT)
        self.text(5.2,47.5,"5V  /  DATA",1.00,SKY)
        self.text(87.5,40.6,"MONO   /   8 OHM",1.21,CORAL)
        self.text(73.2,14.85,"RTC",1.10,SKY)
        self.text(15.95,8.20,"LED BOOST",1.14,MINT)
        self.text(102.3,64.5,"RUN",1.02,AMBER)

def poster(board,views,out):
    width=3570
    height=round(width*views["assembly"].height/views["assembly"].width)
    margin,gap,sidebar=113,85,920
    X=margin*2+width+gap+sidebar
    Y=height+1212
    img=Image.new("RGB",(X,Y),PAPER)
    d=ImageDraw.Draw(img)
    def text(x,y,msg,size,color=INK,face="zh",anchor="lm"):
        d.text((x,y),msg,fill=color,font=font(size,face),anchor=anchor)
    def bar(x0,y,x1,color=RULE,size=3):
        d.line((x0,y,x1,y),fill=color,width=size)
    text(margin,102,"STILLFRAME   /   F      ·      F1C200S",54,TEAL,"code")
    text(X-margin,98,"EP5006S-DCT     /     GT911",44,MUTED,"code","rm")
    text(margin-5,219,"5 英寸桌面电子相框",91,INK,"bold")
    text(X-margin,226,f'{board["w"]:g} × {board["h"]:g} mm    /    {len(board["components"])} 个器件    /    顶面装配',51,MUTED,"zh","rm")
    bar(margin,315,X-margin,INK,4)
    top=344
    img.paste(views["assembly"].resize((width,height),Image.Resampling.LANCZOS),(margin,top))
    rows=[
        (MINT,"显示与触摸",[("J4","40 针上接 RGB666 液晶屏"),("J5","6 针下接 GT911 触摸屏"),("U8","背光驱动"),("RT1","环境光检测")]),
        (AMBER,"操作与存储",[("SW1","硬复位"),("SW2","待机与唤醒"),("SW3/4","上一张与下一张"),("SW5","菜单"),("J2","TF 卡启动与照片存储")]),
        (SKY,"时钟与扩展",[("U6","PCF8563T 实时时钟"),("BT1","CR1220 时钟电池"),("J6","串口无线模块预留")]),
        (CORAL,"音频输出",[("U7","8002A 单声道功放"),("J7","SH 1.0 mm 扬声器接口")])]
    x=margin+width+gap
    y=top+133
    for i,(color,title,devices) in enumerate(rows):
        if i:
            bar(x,y-84,X-margin)
        d.rounded_rectangle((x,y-30,x+19,y+33),radius=4,fill=color)
        text(x+51,y,title,59,INK,"bold")
        y+=108
        for ref,capt in devices:
            text(x+4,y,ref,45,TEAL,"code")
            text(x+208,y,capt,44,MUTED)
            y+=98
        y+=98
    Y0=top+height
    unit=width/(board["w"]+board["margin"]["left"]+board["margin"]["right"])
    for i in range(10):
        d.rectangle((margin+i*unit,Y0+60,margin+(i+1)*unit,Y0+81),fill=INK if i%2==0 else PAPER,outline=INK,width=3)
    text(margin+unit*10+26,Y0+71,"10 mm",38,MUTED,"mono")
    text(margin+width,Y0+70,"箭头指向接口开口，排线座和扬声器座的红点标示第 1 脚。屏体位于板后，图中省略。",40,MUTED,"zh","rm")
    text(X-margin,Y0+70,"仅布局    /    未布线",45,"#8a501d","bold","rm")
    bar(margin,Y0+159,X-margin)
    io_supply=next(p["net"] for p in board["pads"] if p["ref"]=="J6" and p["num"]=="2").removeprefix("V")
    pinrows=[("J1","USB-C","5 V 输入  /  USB 数据"),("J3","UART0 调试","1 GND    2 TX    3 RX"),
             ("J6","UART2 扩展",f"1 GND    2 {io_supply}    3 TX2    4 RX2"),("J7","扬声器","1 SPK+    2 SPK−   两端均不接地")]
    for x,(ref,title,detail) in zip((margin,margin+962,margin+1970,margin+3335),pinrows):
        text(x,Y0+266,ref,57,TEAL,"code")
        text(x+115,Y0+263,title,51,INK,"bold")
        text(x,Y0+369,detail,45,MUTED,"zh" if ref in ("J7","J1") else "mono")
    bar(margin,Y0+469,X-margin)
    text(margin,Y0+571,"J4",57,TEAL,"code")
    text(margin+115,Y0+568,"液晶排线",51,INK,"bold")
    text(margin,Y0+675,"40 针  /  上接",45,MUTED)
    text(margin,Y0+747,"间距 0.5 mm",45,MUTED)
    def function_name(ref,i):
        return board["components"][ref]["names"][str(i)]
    for k in range(40):
        # Read from the part's actual pin table. Hold-down pads are outside the FPC tail.
        x=margin+494+(k%20)*142
        y=Y0+555+(k//20)*151
        text(x,y,str(k+1),35,TEAL,"code","mm")
        text(x,y+58,function_name("J4",k+1),38,INK,"mono","mm")
    x=margin+3350
    text(x,Y0+571,"J5",57,TEAL,"code")
    text(x+115,Y0+568,"触摸座脚号",51,INK,"bold")
    text(X-margin,Y0+569,"下接 0.5 mm",40,MUTED,"zh","rm")
    for k in range(6):
        Xn=x+61+183*k
        text(Xn,Y0+690,str(6-k),36,TEAL,"code","mm")
        text(Xn,Y0+754,function_name("J5",6-k),39,INK,"mono","mm")
    img.save(out/"assembly.png",dpi=(300,300))

def viewer(board,views,out):
    assets={}
    for name,img in views.items():
        mem=io.BytesIO()
        img.save(mem,format="PNG",compress_level=4)
        assets[name]="data:image/png;base64,"+base64.b64encode(mem.getvalue()).decode("ascii")
    desc=board
    payload=json.dumps(desc,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c")
    page=HTML.replace("/*BOARD*/",payload).replace("/*IMAGES*/",json.dumps(assets))
    (out/"board.html").write_text(page,encoding="utf-8")

HTML=r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>StillFrame F · 5 英寸桌面电子相框</title>
<style>
*{box-sizing:border-box}
:root{--ink:#102f38;--muted:#4e666b;--green:#007663;--line:#c3d2cd;--paper:#f4f5f0}
body{background:var(--paper);color:var(--ink);font:15px/1.6 "Segoe UI","Microsoft YaHei",sans-serif;margin:0}
main{margin:auto;padding:18px 3vw;max-width:2160px}
header,.toolbar,.row,footer{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
header{padding-bottom:12px;border-bottom:2px solid var(--ink)}
h1,h2,p{margin:0}
h1{font-size:clamp(22px,2vw,32px);letter-spacing:.01em}
h2{font:700 23px/1.2 Consolas,"Microsoft YaHei",monospace;overflow-wrap:anywhere}
small,.caps,.ref{font:700 14px/1.5 Consolas,monospace;color:var(--green);letter-spacing:.025em}
.caps{letter-spacing:.09em}
.metadata,p,footer{color:var(--muted);font-size:14px}
.metadata b{color:#985318;font-weight:600}
input,select,button{font:inherit;color:inherit;border:1px solid var(--line);background:#fff;border-radius:6px;padding:6px 10px;min-height:36px}
button,select{cursor:pointer}
button:hover,button:focus-visible{border-color:var(--green);color:var(--green)}
button.active{background:var(--green);color:white;border-color:var(--green)}
button.text{background:none;padding:0 3px;border:0;font:600 14px/1.5 Consolas,"Microsoft YaHei",sans-serif;color:var(--green);min-height:25px}
button.text:hover{text-decoration:underline}
button:disabled{cursor:default;color:var(--muted)}
.cluster,.legend{display:flex;align-items:center;gap:6px;flex-wrap:wrap}
.toolbar{padding:13px 0;gap:8px}
.toolbar button{font-size:14px}
.layout{display:grid;grid-template-columns:minmax(0,1fr) clamp(280px,24vw,410px);align-items:start;gap:2.1vw}
.panel{width:100%;overflow:auto;background:#f4f5f0;overscroll-behavior:contain;scrollbar-width:thin;position:relative;min-height:0}
#plot{width:100%;position:relative;cursor:crosshair;user-select:none}
#picture{width:100%;display:block;height:auto;-webkit-user-drag:none}
svg{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}
.legend{gap:8px 20px;color:var(--muted);font-size:13px;padding:10px 0 5px}
.legend i{display:inline-block;width:16px;height:10px;border:1px solid #81949180;margin-right:6px;border-radius:2px}
aside{display:flex;flex-direction:column;min-height:280px;gap:10px;padding-top:13px}
#search{display:flex;gap:6px}input{width:100%;min-width:0}#search button{flex-shrink:0}
select{width:100%}
.info{padding-top:12px;border-top:1px solid var(--line)}
.info p{margin-top:6px;overflow-wrap:anywhere}
#items{overflow:auto;max-height:max(280px,calc(100dvh - 425px));scrollbar-width:thin;scrollbar-color:#9db5ae transparent}
#items .row{border-top:1px solid var(--line);padding:6px 3px 6px 1px;gap:6px;font-size:13px}
#items .row b{flex:1;font-weight:500;white-space:normal;overflow-wrap:anywhere}
#items .row small{min-width:31px}
#items .row.mark{background:#fff0bd}
footer{border-top:1px solid var(--line);margin-top:11px;padding-top:10px;font-size:13px}
#point{font:14px/1.5 Consolas,monospace;color:var(--muted)}#readout{min-height:23px}
#fit{min-width:62px}
#ports{display:grid;grid-template-columns:repeat(7,1fr);gap:5px}
#ports button{min-width:0;padding:3px;min-height:31px;font:700 14px/1.3 Consolas,monospace}
#items .row .pin{background:transparent;border:none;font:700 14px/1.5 Consolas,monospace;color:var(--green);min-height:22px;min-width:31px;text-align:left;padding:0}
#items .row .pin:hover{text-decoration:underline}
@media(max-width:840px){.layout{display:block}aside{padding:18px 0 0}#items{max-height:360px}header{gap:6px}main{padding:14px}.metadata{font-size:13px}.toolbar button{padding:5px 8px}}
</style>
</head>
<body><main>
<header><div><div class="caps">STILLFRAME &nbsp;/&nbsp; F &nbsp;·&nbsp; F1C200S</div><h1>5 英寸桌面电子相框</h1></div><div class="metadata"><span id="metadata"></span><b>　仅布局 · 未布线</b></div></header>
<section class="layout"><div id="board">
<div class="toolbar">
<div class="cluster" id="tabs"><button data-layer="assembly" class="active">顶面装配</button><button data-layer="front">焊盘与网络</button></div>
<div class="cluster"><button id="minus" aria-label="缩小">－</button><button id="fit" title="恢复原比例">100%</button><button id="plus" aria-label="放大">＋</button><button id="reset">清除选择</button></div></div>
<div class="panel" id="panel"><div id="plot"><img id="picture" alt="StillFrame F 顶面布局"><svg id="overlay" xmlns="http://www.w3.org/2000/svg"></svg></div></div>
<div class="legend" id="legend"></div>
<div class="row"><p id="readout" aria-live="polite"></p><span id="point"></span></div>
</div>
<aside>
<form id="search"><input id="ref" list="references" type="search" placeholder="位号、网络、阻容值或立创编号" aria-label="位号、网络、阻容值或立创编号" autocomplete="off"><datalist id="references"></datalist><button type="submit">查找</button></form>
<select id="batch" aria-label="按立创料号高亮同一批 0603 阻容"><option value="">0603 · 选取同料位号</option></select>
<select id="network" aria-label="选择网络"><option value="">高亮同一网络的焊盘</option></select>
<div id="ports" role="group" aria-label="查看板边接口"></div>
<div class="info"><h2 id="title"></h2><p id="subtitle"></p></div>
<div id="items"></div>
</aside></section>
<footer><span id="note"></span><span>顶视图 · 左下角为原点 · 单位 mm</span></footer>
</main>
<script>
const B=/*BOARD*/, images=/*IMAGES*/, C=B.components, $=s=>document.getElementById(s);
const sortNames=(a,b)=>a.localeCompare(b,'en',{numeric:true});
const refs=Object.keys(C).sort(sortNames);
const nets=[...new Set(B.pads.map(p=>p.net).filter(Boolean))].sort(sortNames);
const W=B.w,H=B.h, fmt=n=>Number(n).toFixed(2);
let layer='assembly', chosen='', matchNet='', pin='', zoom=1, group=null;
const lots=new Map();
for(const ref of refs)if(['C0603','R0603'].includes(C[ref].fp)){
 const key=C[ref].lcsc;
 if(!lots.has(key))lots.set(key,[]);
 lots.get(key).push(ref);
}
for(const [key,items] of [...lots.entries()].sort((a,b)=>b[1].length-a[1].length||sortNames(a[1][0],b[1][0]))){
 const c=C[items[0]];
 $('batch').append(new Option(c.value+'  × '+items.length+'　'+key,key));
}
$('batch').onchange=ev=>{
 const k=ev.target.value;
 if(!k)return clearChoice();
 $('ref').value=k;chosen='';matchNet='';pin='';adjust(1);
 info(lots.get(k));
};
function frame(){
 const {left:l,top:t,right:r,bottom:b}=B.margin;
 return layer==='assembly'?{l,t,w:W+l+r,h:H+t+b}:{l:0,t:0,w:W,h:H};
}
for(const key of refs.filter(k=>/^J\d+$/.test(k))){
 const button=document.createElement('button');
 button.textContent=key;button.title=B.guide[key];button.onclick=()=>selectRef(key);
 $('ports').append(button);
}
$('metadata').textContent=fmt(W)+' × '+fmt(H)+' mm    /    '+refs.length+' 个器件    /    '+nets.length+' 个网络';
$('overlay').setAttribute('viewBox','0 0 '+W+' '+H);
$('panel').style.aspectRatio=W+' / '+H;
$('plot').style.aspectRatio=W+' / '+H;
for(const r of [...refs,...nets,...new Set(refs.map(r=>C[r].value))])$('references').append(new Option(r,r));
for(const n of nets)$('network').append(new Option(n,n));
const elt=(tag,attributes)=>{
 const a=document.createElementNS('http://www.w3.org/2000/svg',tag);
 for(const [key,val] of Object.entries(attributes))a.setAttribute(key,val);
 $('overlay').append(a);
};
function draw(){
 $('overlay').replaceChildren();
 if(matchNet||group?.length)elt('rect',{width:W,height:H,fill:'#092029',opacity:.61});
 if(group?.length)for(const r of group){
   const [x,y,u,v]=C[r].body;
   elt('rect',{x:x-.23,y:y-.23,width:u-x+.46,height:v-y+.46,rx:.16,
      stroke:'#fff486','stroke-width':.19,fill:'#ffdb47','fill-opacity':.53});
 }
 if(chosen){
   const [l,t,r,b]=layer==='assembly'?C[chosen].body:C[chosen].ext;
   elt('rect',{x:l-.20,y:t-.20,width:r-l+.40,height:b-t+.40,rx:.15,
               stroke:'#ffe572','stroke-width':.15,fill:'#ffe572','fill-opacity':.08});
 }
 for(const p of B.pads){
   if(!((matchNet&&p.net===matchNet)||(pin&&chosen===p.ref&&p.num===pin)))continue;
   if(p.polygon)elt('polygon',{points:p.polygon.map(t=>t.join(',')).join(' '),fill:'#fff777','fill-opacity':.80,stroke:'#fff777','stroke-width':.076});
   else elt('rect',{x:p.x-p.w/2,y:p.y-p.h/2,width:p.w,height:p.h,rx:p.oval?p.w/2:.02,
       fill:'#fff777','fill-opacity':.80,stroke:'#fff777','stroke-width':.076});
   if(p.hole)elt('rect',{x:p.x-p.holeW/2,y:p.y-p.holeH/2,width:p.holeW,height:p.holeH,rx:Math.min(p.holeW,p.holeH)/2,fill:'#123a40'});
 }
}
function addRow(number,value,button,action,mark=false,focus=null){
 const row=document.createElement('div'),pre=document.createElement(focus?'button':'small'),v=document.createElement('b'),b=document.createElement('button');
 row.className=mark?'row mark':'row';pre.textContent=number;v.textContent=value;b.textContent=button;
 if(focus){pre.className='pin';pre.title='放大查看此焊盘';pre.onclick=focus}
 b.className='text';b.onclick=action;b.disabled=!action;
 row.append(pre,v,b);$('items').append(row);
}
function info(subset=null){
 group=subset;
 const key=group?.length?C[group[0]].lcsc:'';
 const isLot=lots.has(key)&&lots.get(key).length===group.length&&group.every(r=>C[r].lcsc===key);
 $('batch').value=isLot?key:'';
 $('network').value=matchNet;$('items').replaceChildren();
 for(const b of $('ports').children)b.classList.toggle('active',b.textContent===chosen);
 if(chosen){
   const c=C[chosen];
   $('title').textContent=chosen+'  /  '+c.value;
   $('subtitle').textContent=[B.guide[chosen],c.footprintName,c.mpn===c.value?'':c.mpn,c.lcsc,'X '+fmt(c.origin[0])+'  Y '+fmt(H-c.origin[1])+'  '+c.angle+'°'].filter(Boolean).join('  ·  ');
   if(chosen==='J7')$('subtitle').textContent+='。开口朝下，左正右负。3、4 仅用于固定。两端均不可接地。';
   if(chosen==='J4'||chosen==='J5')$('subtitle').textContent+='。'+(chosen==='J4'?'上接':'下接')+'，0.5 mm，开口向上，左端为屏端第 1 脚。'+(chosen==='J5'?'触摸座左起为 6 至 1 脚，座 6 接屏 1 RST。':'液晶座左起为 1 至 40 脚。');
   if(chosen==='J2')$('subtitle').textContent+='。卡口朝下，从底边插入 TF 卡。';
   if(chosen==='J3'||chosen==='J6')$('subtitle').textContent+='。I/O 使用 '+B.pads.find(p=>p.ref==='J6'&&p.num==='2').net+' 电源，TX 和 RX 为主控端信号。';
   $('subtitle').textContent+=' 点击脚号放大焊盘。';
   if(lots.has(c.lcsc)){
      const same=lots.get(c.lcsc);
      addRow('0603',c.lcsc+' · '+same.length+' 颗','同料高亮',()=>{chosen='';pin='';$('ref').value=c.lcsc;adjust(1);info(same)});
   }
   const pads=B.pads.filter(p=>p.ref===chosen).sort((a,b)=>sortNames(a.num,b.num));
   for(const [i,p] of pads.entries()){
     if(i&&p.num===pads[i-1].num)continue;
     const label=c.names[p.num]===p.num?'':c.names[p.num]||'';
     addRow(p.num,label,p.net||'NC',p.net?()=>selectNet(p.net):null,p.num===pin,()=>focusPad(p));
   }
 }else if(matchNet){
   const pads=B.pads.filter(p=>p.net===matchNet);
   $('title').textContent=matchNet;
   $('subtitle').textContent=new Set(pads.map(p=>p.ref)).size+' 个器件，'+pads.length+' 个焊盘。仅显示网络分配，焊盘尚未布线。';
   for(const p of pads){
     if(!C[p.ref])continue;
     addRow(p.ref,'引脚 '+p.num+' · '+C[p.ref].value,'定位',()=>selectRef(p.ref,p.num));
   }
 }else{
   $('title').textContent=subset?'查找结果':'器件索引';
   $('subtitle').textContent=subset?subset.length+' 个匹配的器件。':'点选器件查看引脚，点选网络名高亮焊盘。';
   if(isLot){
     const c=C[group[0]];
     $('title').textContent=c.value+'  /  '+group.length+' 颗';
     $('subtitle').textContent=[c.fp,key,c.mpn].join('  ·  ')+'。黄色标记是本组全部焊接位置。';
   }
   const list=subset||[...new Set([...Object.keys(B.guide),...refs])];
   for(const ref of list)addRow(ref,isLot?'X '+fmt(C[ref].origin[0])+'   Y '+fmt(H-C[ref].origin[1]):B.guide[ref]||C[ref].value,'定位',()=>{if(isLot)adjust(3);selectRef(ref)});
 }
 $('items').scrollTop=0;
 const row=$('items').querySelector('.mark');if(row)$('items').scrollTop=row.offsetTop-$('items').firstChild.offsetTop;
 draw();
}
function updateLayer(next){
 layer=next;$('picture').src=images[layer];
 const {l,t,w,h}=frame();
 $('overlay').setAttribute('viewBox',[-l,-t,w,h].join(' '));
 $('plot').style.aspectRatio=$('panel').style.aspectRatio=w+' / '+h;
 for(const b of $('tabs').children)b.classList.toggle('active',b.dataset.layer===layer);
 $('note').textContent=layer==='assembly'?'箭头指向接口开口。排线座和扬声器座的红点标示第 1 脚。屏体在板后，封装为装配示意。':'焊盘位置和网络来自嘉立创 EDA 工程。单击焊盘即可查看同网端点。';
 $('legend').replaceChildren();
 const rows=layer==='assembly'?[['#68e0b8','显示与触摸'],['#ff9c80','音频输出'],['#ffd583','按键与指示'],['#87cde9','时钟与扩展']]:[['#e9c388','焊盘'],['#fff777','选中网络'],['#f4f5f0','安装孔与定位孔']];
 for(const [c,s] of rows){const a=document.createElement('span'),i=document.createElement('i');i.style.background=c;a.append(i,s);$('legend').append(a)}
 $('readout').textContent='';draw();
}
function selectRef(r,p=''){
 chosen=r;matchNet='';pin=p;$('ref').value=r;info();
 const c=p?B.pads.find(q=>q.ref===r&&q.num===p)||C[r]:C[r],a=$('panel'),b=$('plot');
 const {l,t,w,h}=frame();
 a.scrollLeft=(c.x+l)*b.clientWidth/w-a.clientWidth/2;
 a.scrollTop=(c.y+t)*b.clientHeight/h-a.clientHeight/2;
}
function focusPad(p){
 updateLayer('front');adjust(Math.max(zoom,3));selectRef(p.ref,p.num);
}
function selectNet(net){
 matchNet=net;chosen='';pin='';$('ref').value=net;
 if(layer==='assembly'&&net)updateLayer('front');
 if(net)adjust(1);
 info();
}
function clearChoice(){selectNet('');$('readout').textContent=''}
function hit(ev){
 const b=$('plot').getBoundingClientRect();
 const f=frame(),x=(ev.clientX-b.left)*f.w/b.width-f.l,y=(ev.clientY-b.top)*f.h/b.height-f.t;
 $('point').textContent=x<0||y<0||x>W||y>H?'':'X '+fmt(x)+'   Y '+fmt(H-y);
 if(layer==='assembly'){
   for(const [r,[l,t,q,u]] of Object.entries(B.labels)){
     if(x>=l&&x<=q&&y>=t&&y<=u)return {ref:r,label:r+'  ·  '+C[r].value};
   }
   for(const r of refs){
     const [l,t,q,u]=C[r].body;
     if(x>=l-.04&&x<=q+.04&&y>=t-.04&&y<=u+.04)return {ref:r,label:r+'  ·  '+C[r].value};
   }
 }
 for(const p of B.pads)if(p.ref&&Math.abs(p.x-x)<p.w/2+.03&&Math.abs(p.y-y)<p.h/2+.03)
    return {ref:p.ref,pin:p.num,net:p.net,label:p.ref+'.'+p.num+'   /   '+(p.net||'NC')};
 return null;
}
function adjust(value){
 const panel=$('panel'),old=zoom;
 const cx=(panel.scrollLeft+panel.clientWidth/2)/old,cy=(panel.scrollTop+panel.clientHeight/2)/old;
 zoom=Math.min(5,Math.max(1,value));
 $('plot').style.width=zoom*100+'%';$('fit').textContent=Math.round(100*zoom)+'%';
 panel.scrollLeft=cx*zoom-panel.clientWidth/2;
 panel.scrollTop=cy*zoom-panel.clientHeight/2;
}
$('minus').onclick=()=>adjust(zoom-.5);$('plus').onclick=()=>adjust(zoom+.5);$('fit').onclick=()=>adjust(1);
$('reset').onclick=clearChoice;
$('network').onchange=e=>selectNet(e.target.value);
for(const b of $('tabs').children)b.onclick=()=>updateLayer(b.dataset.layer);
$('search').onsubmit=e=>{
  e.preventDefault();const s=$('ref').value.trim().toUpperCase();
  if(!s)return clearChoice();
  if(refs.includes(s))return selectRef(s);
  const n=nets.find(x=>x.toUpperCase()===s);
  if(n)return selectNet(n);
  const exact=refs.filter(r=>[C[r].value,C[r].lcsc,C[r].fp].some(v=>v.toUpperCase()===s));
  const results=exact.length?exact:refs.filter(r=>[C[r].value,C[r].mpn,C[r].lcsc,C[r].fp,C[r].footprintName,B.guide[r]].filter(Boolean).some(v=>v.toUpperCase().includes(s)));
  if(results.length===1)return selectRef(results[0]);
  chosen='';matchNet='';pin='';adjust(1);info(results);
};
$('plot').onpointermove=e=>{$('readout').textContent=hit(e)?.label||''};
$('plot').onpointerleave=()=>{$('readout').textContent='';$('point').textContent=''};
$('plot').onclick=e=>{const h=hit(e);if(h?.net)selectNet(h.net);else if(h?.ref)selectRef(h.ref,h.pin);else clearChoice()};
document.addEventListener('keydown',e=>{if(e.key==='Escape')clearChoice()});
updateLayer('assembly');info();
</script></body></html>"""

def main(src,target):
    out=Path(target)
    out.mkdir(parents=True,exist_ok=True)
    b=read_doc(src)
    top=BoardImage(b)
    views=dict(front=top.img)
    top.populate()
    views["assembly"]=top.img
    poster(b,views,out)
    viewer(b,views,out)
    nets={p["net"] for p in b["pads"] if p["net"]}
    print(f'{len(b["components"])} components, {len(b["pads"])} pads and mechanical holes, '
          f'{len(nets)} logical nets. Placement only.')
    print(out/"assembly.png",out/"board.html")

if __name__=="__main__":
    if len(sys.argv)!=3: sys.exit(__doc__)
    main(*sys.argv[1:])
