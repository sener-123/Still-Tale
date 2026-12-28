"""StillFrame F placement. Library origins in mm, +Y up, CCW on the top layer.

The board editor places the native library footprints directly. The pad views
below are only for net and clearance checks. They never define copper.
"""
from collections import defaultdict
from data import *
import vendor

W,H=112,68
holes=[(3.5,3.5),(108.5,3.5),(3.5,64.5),(108.5,64.5)]
MIL_MM=.0254

def rotate(x,y,ang):
    assert ang%90==0
    return [(x,y),(-y,x),(-x,-y),(y,-x)][int(ang//90)%4]

def pad_dimensions(shape):
    """Unrotated width and height in mils. USB-C has four polygon pads."""
    if shape['padType']!='POLYGON':
        return shape['width'],shape['height']
    assert all(t=='L' for t in shape['path'] if isinstance(t,str))
    pts=[v for v in shape['path'] if not isinstance(v,str)]
    assert len(pts)>=6 and not len(pts)%2
    return tuple(max(v)-min(v) for v in (pts[::2],pts[1::2]))

def lands(fp):
    """Number, nominal centre, extents and major drill size in mm."""
    for _,pad in vendor.footpads(fp):
        if not pad.get('plated',True) or not pad.get('num'):continue
        width,height=pad_dimensions(pad['defaultPad'])
        angle=pad.get('padAngle',0)
        assert angle%90==0
        if angle%180:width,height=height,width
        hole=pad.get('hole') or {}
        drill=max(hole.get(k,0) for k in ('width','height','diameter'))
        yield (str(pad['num']),pad['centerX']*MIL_MM,pad['centerY']*MIL_MM,
               width*MIL_MM,height*MIL_MM,drill*MIL_MM)

# Each entry holds the library origin X/Y and rotation. Both FPCs open to
# the north. Their contact rows are at Y=61.85 and 62.05. The J5 library
# numbers run right to left, so the panel-to-connector map lives in pinmap.json.
_coords=json.loads(Path(__file__).with_name('placement_native.json').read_text('utf8'))
place={ref:tuple(vals) for ref,vals in _coords.items()}
assert set(parts)==set(place),set(parts)^set(place)
pads={}
nets=defaultdict(list)
for ref,(x,y,a) in place.items():
    p=parts[ref]
    assert vendor.footprint(p).oid==vendor.footprint(vendor.byfp(p['fp'])).oid,ref
    pin_nets=vendor.pins(ref)
    seen=set()
    for n,s,t,w,h,dr in lands(p['fp']):
        X,Y=rotate(s,t,a)
        if a%180:w,h=h,w
        seen.add(n)
        key=ref+'.'+n
        while key in pads:key+='_'
        net=pin_nets[n]
        pads[key]=(round(x+X,5),round(y+Y,5),w,h,dr,net)
        if net:nets[net].append(key)
    assert seen==set(pin_nets),(ref,seen^set(pin_nets))

if __name__=='__main__':
    for ref,count,row in [('J4',40,61.85),('J5',6,62.05)]:
        for logical in range(1,count+1):
            k=ref+'.'+vendor.libnum(ref,logical)
            x,y,*_,net=pads[k]
            expected=place[ref][0]+.5*(logical-(count+1)/2)
            assert abs(x-expected)<.001 and abs(y-row)<.001,k
            assert net==parts[ref]['pins'][str(logical)],k
    print('Components',len(place),'Nets',len(nets),'Pads',len(pads))
