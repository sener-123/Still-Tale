"""Audit the released physical pin table using JLCEDA exports, then write UTF-8 BOM and position files."""
from pathlib import Path
import csv,json,math,zipfile,re,sys,hashlib
from collections import Counter,defaultdict
from layout import *
from preview import read_doc
root=Path(__file__).resolve().parents[1]
r=root/'reports'
def table(file,header,rows):
    with (r/file).open('w',encoding='utf-8-sig',newline='') as f:
        c=csv.writer(f);c.writerow(header);c.writerows(rows)
def load(name):return json.loads((r/name).read_text(encoding='utf8'))
def compare():
    sch,pcb=[load(k+'_netlist.json')['components'] for k in ('sch','pcb')]
    assert set(sch)==set(pcb)=={uid('id:'+ref) for ref in parts}
    note=[];errors=[]
    for ref,p in parts.items():
        k=uid('id:'+ref)
        for key,val in [('Supplier Part',p['lcsc']),('Manufacturer Part',p['mpn']),('Designator',ref),('Unique ID',k),('Device',vendor.device(p).oid),('Footprint',vendor.footprint(p).oid),('Assembly Label',p['value'])]:
            for side,doc in [('sch',sch),('pcb',pcb)]:
                if doc[k]['props'].get(key)!=val:errors.append([side,ref,key,val,doc[k]['props'].get(key)])
        for export in (sch,pcb):assert (export[k]['props'].get('Value') or '')==catalog[p['lcsc']].get('Value',''),ref
        assert pcb[k]['props']['Channel ID']==sch[k]['props']['Channel ID']
        for doc in (sch,pcb):assert set(doc[k]['pinInfoMap'])==set(vendor.pins(ref)),ref
        for n,net in vendor.pins(ref).items():
            a,b=[doc[k]['pinInfoMap'][n]['net'] or '' for doc in (sch,pcb)]
            if a!=net or b!=net:errors.append([ref,n,net,a,b])
            note.append([ref,n,vendor.names(ref)[n],net,a,b,'OK' if a==b==net else 'CHECK'])
    table('pins.csv',['位号','脚号','引脚','设计网络','原理图读回','PCB 读回','结果'],note)
    board=read_doc(root/'StillFrame/pcb/StillFrame F.epcb2')
    assert (round(board['w'],4),round(board['h'],4))==(W,H)
    expected={(n.split('.')[0],n.split('.')[1].strip('_'),net):(x,y,w,h,dr) for n,(x,y,w,h,dr,net) in pads.items()}
    got={(p['ref'],p['num'],p['net']):(p['x'],H-p['y'],p['w'],p['h'],p['hole']) for p in board['pads'] if p['ref']}
    assert len(expected)==len(got)==len(pads)==467 and expected.keys()==got.keys()
    # Both views round their millimetres independently after mil conversion.
    error=max(abs(x-y) for k in expected for x,y in zip(expected[k],got[k]))
    assert error<.00002,error
    actual={}
    for line in (root/'StillFrame/pcb/StillFrame F.epcb2').read_text('utf8').splitlines():
        if line.startswith('{"type":"COMPONENT"'):
            data=json.loads(line[:-1].split('||',1)[1])
            if 'layerId' in data:actual[data['attrs']['Unique ID']]=data
    pos=[]
    for ref,q in board['components'].items():
        p=parts[ref];x,y,a=place[ref]
        rec=actual[uid('id:'+ref)]
        assert abs(x-rec['x']*.0254)<.0001 and abs(y-rec['y']*.0254)<.0001 and a==rec['angle'],ref
        pos.append([ref,p['value'],pattern_title(p['fp']),round(x,5),round(y,5),a,'Top','THT' if p['fp'].startswith('HDR') or p['fp']=='LDR5' else ('SMT+SHIELD' if ref=='J1' else 'SMT')])
    table('position.csv',['Designator','Value','Footprint','X_mm','Y_mm','Rotation_CCW_deg','Layer','Mount'],pos)
    table('nets.csv',['网络','焊盘数量','焊盘列表'],[[n,len(nets[n]),' '.join(nets[n])] for n in sorted(nets)])
    print('matching',len(parts),len(note),len(nets),len(got),'errors',errors)
    assert not errors
    assert min(map(len,nets.values()))>=2
    actual_type=Counter();owners={}
    for line in (root/'StillFrame/pcb/StillFrame F.epcb2').read_text('utf8').splitlines():
        left,right=map(json.loads,line[:-1].split('||',1))
        typ=left['type']
        if typ=='DOCHEAD':scope=right['docType']
        if scope!='PCB':continue
        if typ=='COMPONENT':owners[right['attrs']['Unique ID']]=left['id']
        if typ in ['VIA','POUR','POURED','LINE','FILL','ARC','TRACK'] or typ=='POLY' and right['layerId'] in [1,2]:actual_type[typ]+=1
    assert not actual_type,actual_type
    assert all(d['ok'] for d in load('format.json').values())
    assert load('sch_drc.json')==[], 'A clean native schematic DRC is expected.'
    drc=load('pcb_drc.json')
    assert drc['failedItems']==0 and drc['totalCount']==len(drc['violations'])
    unconnected={v['obj1'] for v in drc['violations'] if v['errorType']=='No Connection'}
    assigned={owners[uid('id:'+ref)]+pid for ref,p in parts.items() for pid,pad in vendor.footpads(p['fp']) if vendor.pins(ref)[str(pad['num'])]}
    # Report every non-routing DRC violation. Preserve the editor's safety rules.
    spacing=[v for v in drc['violations'] if v['errorType']=='Safe Spacing']
    # Measure all five adjacent gaps directly on the saved native footprint.
    # The original F-board rule for two SMD pads on 1 oz copper is 5.9843 mil.
    assert len(unconnected)==drc['totalCount'] and not spacing,drc['totalCount']
    limit=5.9843*.0254
    contacts=sorted((p for p in board['pads'] if p['ref']=='J5' and int(p['num'])<=6),key=lambda p:p['x'])
    assert [p['num'] for p in contacts]==list('654321')
    assert [p['net'] for p in contacts]==['TP_RST_N','V3V20','GND','TP_INT','I2C_SDA','I2C_SCL']
    pairs=[]
    for a,b in zip(contacts,contacts[1:]):
        pitch=b['x']-a['x']
        gap=pitch-(a['w']+b['w'])/2
        assert abs(pitch-.5)<.001 and abs(a['y']-b['y'])<.001 and gap>=limit,(a,b)
        pairs.append([a['num'],b['num'],round(pitch,6),round(gap,6),round(limit,6),round(gap-limit,6),'OK'])
    table('J5-spacing.csv',['左焊盘','右焊盘','中心距_mm','净间距_mm','规则下限_mm','余量_mm','结果'],pairs)
    print('drc pads',len(unconnected),len(assigned),'miss',len(assigned-unconnected),'excess',len(unconnected-assigned))
    assert unconnected==assigned
    return dict(components=len(parts),pins=len(note),NC=sum(not v[3] for v in note),nets=len(nets),electrical_pads=len(pads),pad_differences=0,max_pad_export_rounding_mm=round(error,7),netlist_differences=errors,track_segments=0,vias=0,pours=0,fills=0,pcb_unrouted_pads=len(unconnected),pcb_drc_passed=not drc["violations"],pcb_spacing_violations=len(spacing),j5_min_clearance_mm=min(x[3] for x in pairs),sch_warnings=len(load('sch_drc.json')))
def bom():
    data=defaultdict(list)
    prices={'C2879851':6.6722,'C79313':.0966,'C194395':.0537,'C53099':.0655,'C7440':.4828,'C329448':.0517,'C58756':.5666,'C2827654':.045}
    for ref,p in parts.items():
        notes={'SOC':'带 64 MB DDR1，裸焊盘接地','BUCK':'反馈基准 0.6 V，注意 NRND 状态','LDO':'CE 高有效，核对输出电压及温升','R':'厚膜 1%，0603','C':'X5R / X7R，建议耐压 10 V，核直流偏压','L':'屏蔽电感，按原型号核对饱和曲线','LED':'0603，1 脚为阴极','PANEL':'40P 0.50 mm，1 脚在左，上接。配 EP5006S-DCT，屏体另计',
               'TOUCH':'6P 0.50 mm 抽屉式下接，H2.0，排线厚 0.30 mm，座 6→1 对应屏 1→6，座 6 为 RST，座 1 为 SCL，GT911',
               'RTC':'PCF8563T，7 位地址 0x51，SO8，注意非 TSSOP 版',
               'XTAL32':'无源音叉晶体，按 12.5 pF 负载设计，需校时',
               'COIN':'此料号为电池座，另配一次性 CR1220，正极朝上',
               'ORING':'双二极管共阴极，3 脚到 VRTC','WIFI':'选装，2.54 mm 直针，3.20 V 串口',
               'AMUTE':'1 G、2 S、3 D，栅极低时功放关断','AMP':'SOP8，3 脚按图 3 接 BYP，锁定厂牌并复核',
               'SPEAKER':'JST SH 1.0 mm 侧插，配 SHR-02V-S。1 为正，2 为负，8 Ω 2 W，两端均不得接地',
               'USBC':'16 触点，4 个外壳槽孔及 2 个定位孔，仅用 5 V',
               'FUSE':'自恢复保险，按保持电流及箱内温度复核',
               'USBTVS':'USB 2.0 数据保护阵列','LEDCC':'SOT-23-6 DBV 版本，FB 为 6 脚',
               'D':'升压肖特基，60 V，1 脚为阴极','LDR':'光敏电阻，向外透光，避开背光漏光',
               'SD':'自弹式，9 脚 CD 悬空，10 至 13 接地，需另购存储卡','SW':'两焊盘常开，3.9 × 2.93 mm','XTAL':'无源 24 MHz，CL 12 pF，1/3 有源端，2/4 接地'}.get(p['kind'],'2.54 mm 单排直针，库孔径 1.10 mm')
        if p['value'].endswith('pF'):notes='C0G / NP0，±5%，50 V，0603'
        if p['value']=='100nF':notes='X7R，50 V，±10%，0603'
        if ref in ('R3','R4'):notes='0603 薄膜，0.1%，25 ppm/℃，共用 I/O 电源反馈，锁定阻值和精度'
        notes={'C72':'2.2 µF，必须为 50 V，1206，核对 20 V 下有效容量','C71':'补偿电容，220 nF X7R ≥10 V，0603','R73':'背光电流设定，4.53 Ω，1%，0603','R63':'0 Ω 跳线，HPCOM 反馈','C51':'22 pF，C0G，按 RTC 实测频偏调整','L3':'背光升压用，10 µH，核对饱和电流'}.get(ref,notes)
        code=p['lcsc']
        assert code and catalog[code]['Manufacturer Part']==p['mpn']
        if p['kind'] in ('C','R','FUSE','L','LED'):notes=catalog[code]['LCSC Part Name']+' · '+notes
        data[p['value'],p['fp'],p['mpn'],code,notes].append(ref)
    rows=[];total=0
    for (val,fp,mpn,code,notes),refs in data.items():
        price=prices.get(code,'');subtotal=round(price*len(refs),4) if price else ''
        if price:total+=subtotal
        rows.append([' '.join(refs),len(refs),val,fp,mpn,code,notes,price,subtotal,('https://item.szlcsc.com/'+catalog[code]['Datasheet'].rsplit('/',1)[-1] if catalog[code]['Datasheet'].endswith('.html') else 'https://www.lcsc.com/product-detail/'+code+'.html') if code else '',pattern_title(fp)])
    table('BOM.csv',['位号','单板数量','标称值','封装代号','型号或选型条件','立创编号','注意事项','IC参考单价_USD_十板','单板IC小计_USD','料号页','工程封装'],rows)
    order=[]
    for code,rec in catalog.items():
        refs=rec["refs"]
        assert all(parts[ref]['lcsc']==code for ref in refs)
        order.append([",".join(refs),len(refs),rec["Manufacturer Part"],rec["Manufacturer"],rec["Supplier Footprint"],registry[code]["footprintName"],code])
    assert len(order)==52 and sum(x[1] for x in order)==len(parts)
    table('JLC-BOM.csv',['Designator','Quantity','Manufacturer Part','Manufacturer','Package','Footprint','LCSC Part #'],order)
    table('LCSC-order.csv',['商品编号','数量'],[[row[-1],row[1]] for row in order])
    print('BOM lines' ,len(rows),'chips USD',total)
    return round(total,4)

def mechanical():
    import itertools
    b=read_doc(root/'StillFrame/pcb/StillFrame F.epcb2')
    rects={ref:p['body'] for ref,p in b['components'].items()}
    pocket=[p for p in b['pads'] if p.get('ownerRef')=='J1' and not p['plated']]
    assert len(pocket)==2 and all(abs(p['hole']-.6)<.001 for p in pocket)
    assert sorted((round(p['holeW'],2),round(p['holeH'],2)) for p in b['pads'] if p['ref']=='J1' and p['hole'])==[(1.2,.8)]*2+[(1.5,.8)]*2
    tfholes=[p for p in b['pads'] if p.get('ownerRef')=='J2' and not p['plated']]
    assert sorted((round(v['x'],3),round(H-v['y'],3),round(v['hole'],3)) for v in tfholes)==[(49.05,3.80,1.0),(57.05,3.80,1.0)]
    assert sorted(round(v['hole'],3) for v in b['pads'] if v.get('ownerRef')=='BT1' and not v['plated'])==[1.3,1.5]
    assert sum(not v['ref'] for v in b['pads'])==10
    for label,width in [('J4',20.50),('J5',3.50)]:
        x=place[label][0]
        for ref,rec in rects.items():
            if ref!=label:assert not (rec[0]<x+width/2 and rec[2]>x-width/2 and rec[1]<rects[label][1]),(label,ref)
    hole_coords=sorted((p['x'],round(H-p['y'],5)) for p in b['pads'] if not p['ref'] and not p['plated'] and abs(p['hole']-2.7)<.001)
    assert hole_coords==sorted(holes)
    def distance(a,b):
        return math.hypot(max(0,a[0]-b[2],b[0]-a[2]),max(0,a[1]-b[3],b[1]-a[3]))
    def circle_distance(r,x,y,radius):
        return distance(r,(x,y,x,y))-radius
    def gap(ref,ref2):
        a,b=rects[ref],rects[ref2]
        return distance(a,b)
    gaps=sorted((round(gap(r,t),4),r,t) for r,t in itertools.combinations(rects,2))
    print('courtyard',gaps[:6])
    assert gaps[0][0]>0
    for ref,(x,y,X,Y) in rects.items():
        if ref=='J1':assert abs(x+.82)<.001
        elif ref=='J2':assert abs(Y-H-.20)<.001
        else:assert min(x,y,W-X,H-Y)>=.3,ref
    holes_gap=min(circle_distance(body,x,H-y,2.75) for body in rects.values() for x,y in holes)
    assert holes_gap>0
    ptab=[];expect={};free=[];roundpads=[]
    sch=load('sch_netlist.json')['components']
    for p in b['pads']:
        ref=p['ref'];num=p['num']
        if not ref:
            ref='MH'+str(1+len(free));num='0';free.append(ref+'.'+num);roundpads.append(free[-1]);name=''
        else:name=sch[uid('id:'+ref)]['pinInfoMap'][num]['net'] or ''
        while ref+'.'+num in expect:num+='_'
        expect[ref+'.'+num]=name
        if p['oval'] and abs(p['w']-p['h'])<.001 and ref+'.'+num not in roundpads:roundpads.append(ref+'.'+num)
        ptab.append([ref,num,'*' if p['hole'] else 'T',round(p['x'],5),round(H-p['y'],5),round(p['w'],5),round(p['h'],5),p['net']])
    paths={'pixel_clock':['U1.26','R19.1'],'xtal_in':['U1.51','Y1.1'],'xtal_out':['U1.52','Y1.3'],'sd_start':['U1.56','R10.1'],'sd_end':['R10.2','J2.5'],
           'lcd_supply':['J4.4','C41.1'],'ctp_supply':['J5.2','C43.1'],'rtc_oscin':['U6.1','Y2.1'],'rtc_oscout':['U6.2','Y2.2'],
           'led_sw':['L3.2','U8.3','D10.2'],'audio_supply':['U7.6','C66.1'],'usb_minus':['J1.A7','D9.1'],'usb_plus':['J1.A6','D9.3'],
           'buck1_in':['U2.4','C1.1'],'buck2_in':['U3.4','C4.1']}
    pairs=[['D10.1','J4.2'],['R73.1','J4.1'],['J5.6','U1.38'],['J5.5','U1.37'],['J5.1','U1.61'],['J5.4','U1.39'],['J4.30','R19.2'],['J4.31','U1.62'],['J4.32','U1.28'],['J4.33','U1.29'],['J4.34','U1.27'],['J7.1','U7.8'],['J7.2','U7.5'],['U1.43','U8.2'],['J6.3','U1.42'],['J6.4','U1.41']]
    pairs.extend([['U1.'+str(i),'J4.'+str(j)] for i,j in zip([6,7,8,9,10,11,12,13,14,15,16,17,18,19,21,23,24,25],[*range(23,29),*range(15,21),*range(7,13)])])
    def physical(terminal):
        ref,num=terminal.split('.')
        return ref+'.'+vendor.libnum(ref,num)
    pairs=[[physical(a),physical(z)] for a,z in pairs]
    paths={name:[physical(p) for p in endpoints] for name,endpoints in paths.items()}
    for a,z in pairs:assert pads[a][5]==pads[z][5] and pads[a][5],(a,z)
    d=dict(board=[W,H],edge=.25,gap=.152,pads=ptab,expect=expect,paths=paths,round_pads=roundpads,free_pads=free,pairs=pairs)
    (r/'layout.json').write_text(json.dumps(d,indent=1,ensure_ascii=False),encoding='utf8')
    port_manifest(b,rects)
    return dict(mounting_holes=len(holes),battery_alignment_holes=2,tf_alignment_holes=2,tf_overhang_mm=.2,usb_alignment_holes=2,usb_shield_slots=4,hole_head_5_5mm_gap=round(holes_gap,3),usb_overhang_mm=.82,closest_nominal_envelopes_mm=gaps[0],fpc_exit_zones_clear=True)
def port_manifest(b,rects):
    # Edge is a design requirement. Actual mouth and face derive from the footprint transform.
    bodies={k:[round(x,5),round(H-Y,5),round(X,5),round(H-y,5)] for k,(x,y,X,Y) in rects.items()}
    for i,(x,y) in enumerate(holes,1):bodies['HEAD'+str(i)]=[x-2.75,y-2.75,x+2.75,y+2.75]
    ports=[]
    def port(ref,edge,face,offset,span,inset,reach,out):
        q=b['components'][ref]
        x,y=q['origin'];dx,dy=rotate(*offset,int(q['angle']))
        if face!='Z':
            face='NESW'[('NESW'.index(face)-int(q['angle'])//90)%4]
        ports.append(dict(ref=ref,edge=edge,face=face,mouth=[round(x+dx,5),round(H-y+dy,5)],span=span,inset=inset,reach=reach,out=out))
    port('J1','W','S',(0,-5.22),12,[-1,-.6],3,12)
    port('J2','S','S',(-.95,-9.7),15,[-.4,0],6,7)
    port('J3','S','Z',(0,0),9,[1.9,3],2,4)
    port('J4','N','S',(0,-4.39),26.90,[0,1.2],4,7)
    port('J5','N','S',(0,-3.80),9.90,[0,1.2],4,7)
    port('J6','S','Z',(0,0),11.7,[1.9,3],2,4)
    port('J7','S','S',(0,-2.6375),6.2,[0,1],2,10)
    port('SW1','N','Z',(0,0),8,[2.5,4],2,3)
    for n in range(2,6):port('SW'+str(n),'E','Z',(0,0),9,[2.5,4],2,3)
    port('RT1','N','Z',(0,0),6,[3,4],2,3)
    assert {k['ref'] for k in ports if k['ref'].startswith('J')}=={k for k in rects if k.startswith('J')}
    data=dict(board=[W,H],bodies=bodies,ports=ports)
    (r/'ports.json').write_text(json.dumps(data,indent=1),encoding='utf8')
if __name__=='__main__':
    stats=compare()
    stats['ic_usd']=bom()
    stats['mechanical']=mechanical()
    (r/'audit.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False),encoding='utf8')
    print(stats)

