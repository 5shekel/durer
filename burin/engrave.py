"""Direct RS-274X writer. Coordinates in mm on the face, from upper left."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import cv2 as cv
import numpy as np
from scipy.interpolate import CubicSpline

base = Path(__file__).resolve().parent
P = 40
W,H = 320*P,217*P
origin = np.array([110,134])
shape = (34*P,85*P)
def px(p):
    return np.rint((np.array(p)-origin)*P).astype(np.int32)

def grow(a,r):
    n = round(r*P)
    return cv.dilate(a,cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*n+1,)*2))

def curve(a,points,w):
    p = np.array(points)
    t = np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
    line = CubicSpline(t,p,bc_type='natural')(np.linspace(0,t[-1],int(t[-1]*P)+2))
    # Modulate pressure along the cut instead of dragging a fixed aperture.
    s = np.linspace(0,t[-1],len(line))
    tangent = np.gradient(line,axis=0)
    normal = tangent[:,::-1]*[-1,1]/np.linalg.norm(tangent,axis=1)[:,None]
    line += normal*(.026*np.sin(7*s)*np.sin(np.pi*s/s[-1]))[:,None]
    side = normal*(w/2+.023*np.sin(4*s)+.012*np.sin(10*s))[:,None]
    cv.fillPoly(a,[px(np.vstack([line+side,(line-side)[::-1]]))],1)

def soften(a):
    # Round both ink and paper tips with a circular tool, retaining isolated dots.
    disc = cv.getStructuringElement(cv.MORPH_ELLIPSE,(7,7))
    a = cv.morphologyEx(a,cv.MORPH_CLOSE,disc)
    a = cv.morphologyEx(a,cv.MORPH_OPEN,disc)
    return (cv.GaussianBlur(a*255,(7,7),1.25)>125).astype('uint8')

img = cv.imread(str(base.parent/'DP815897.jpg'),0)[76:2536,72:3722]
contrast = cv.addWeighted(cv.GaussianBlur(img,(0,0),9),.65,img,-1,160)
ink = (cv.resize(contrast,(W,H),interpolation=cv.INTER_CUBIC)>115).astype('uint8')
ink[:40] = ink[-40:] = 0
ink[:,:40] = ink[:,-40:] = 0
ink = soften(ink)
x,y = origin*P
roi = ink[y:y+shape[0],x:x+shape[1]]
original = roi.copy()

# Hand solder lands: terminal centres, nominal wetting widths and heights.
pads = {
    'Q1.G':('SENSE',157,153.65,1.10,.65),
    'Q1.S':('GND',157,155.55,1.10,.65),
    'Q1.D':('AIN',159.1,154.6,1.10,.65),
    'R1.1':('SENSE',154.6,153.85,.94,.80),
    'R1.2':('GND',154.6,155.35,.94,.80),
    'R2.1':('AIN',160.7,157.8,.80,.94),
    'R2.2':('VCC',162.2,157.8,.80,.94),
    'R3.1':('DRIVE',170.75,154.65,.80,.94),
    'R3.2':('VCC',169.25,154.65,.80,.94),
    'J1.1':('GND',156.5,158.9,1.55,1.55),
    'J1.2':('AIN',159.7,160.4,1.55,1.55),
    'J1.3':('VCC',163,161.2,1.55,1.55)}

def blank():
    return np.zeros(shape,np.uint8)

def land(ref,x,y,w,h):
    # Overlapping cuts with staggered, tapered ends. Follow the diagonal
    # hatching above the wheel and turn down along the rim at the wire ends.
    cuts = {
        'Q1.G':(-.73,[(-.76,.31),(-.52,.55),(-.37,.85)]),
        'Q1.S':(-.84,[(-.81,.30),(-.50,.58),(-.33,.83)]),
        'Q1.D':(-.79,[(-.87,.24),(-.56,.48),(-.35,.89)]),
        'R1.1':(-1.11,[(-.86,.22),(-.52,.51),(-.27,.78)]),
        'R1.2':(-.94,[(-.77,.38),(-.49,.53),(-.33,.87)]),
        'R2.1':(-1.31,[(-.81,.30),(-.49,.52),(-.33,.74)]),
        'R2.2':(1.34,[(-.43,.68),(-.56,.52),(-.70,.23)]),
        'R3.1':(-.46,[(-.55,.33),(-.45,.57),(-.33,.80)]),
        'R3.2':(1.28,[(-.68,.35),(-.48,.52),(-.22,.63)]),
        'J1.1':(-1.38,[(-1.03,.28),(-.72,.67),(-.43,.95),(-.23,.84)]),
        'J1.2':(.48,[(-.98,.32),(-.67,.51),(-.39,.75),(-.17,1.02)]),
        'J1.3':(1.04,[(-1.07,.22),(-.73,.48),(-.39,.81),(-.19,1.10)])}
    angle,spans = cuts[ref]
    a = blank()
    along = np.array([np.cos(angle),np.sin(angle)])*max(w,h)
    across = np.array([-np.sin(angle),np.cos(angle)])*min(w,h)
    for i,(lo,hi) in enumerate(spans):
        t = np.linspace(0,1,50)
        u = lo+(hi-lo)*t
        v = (i/(len(spans)-1)-.5)*.65 + .12*np.sin(3.2*u+i*.34)
        half = (.055+.17*np.sin(t*np.pi)**1.6)*(1+.09*np.sin(12*t+i))
        if ref.startswith('J'):
            half = .057+.142*np.sin(t*np.pi)**2
        spine = [x,y]+u[:,None]*along+v[:,None]*across
        edge = half[:,None]*across
        cv.fillPoly(a,[px(np.vstack([spine-edge,(spine+edge)[::-1]]))],1)
    return soften(a)

lands = blank()
nets = {n:blank() for n,*_ in pads.values()}
for ref,(n,x0,y0,w,h) in pads.items():
    mark = land(ref,x0,y0,w,h)
    lands |= mark
    nets[n] |= mark

def join_hatching(n,outline,anchor):
    # Join substantial ink islands to the growing electrode across the
    # shortest local gaps. Work on eroded cores so a hairline is not a join.
    window = blank()
    cv.fillPoly(window,[px(outline)],1)
    texture = soften(original & window)
    tool = cv.getStructuringElement(cv.MORPH_ELLIPSE,(7,7))
    core = cv.erode(texture,tool)
    _,lab,stats,_ = cv.connectedComponentsWithStats(core)
    ys,xs = np.where(core & (1-cv.erode(core,np.ones((3,3),np.uint8))))
    points = np.column_stack((xs,ys))
    ids = lab[ys,xs]
    root = ids[np.linalg.norm(points-px(anchor),axis=1).argmin()]
    from scipy.spatial import cKDTree
    reached = {root}
    bridges = blank()
    while True:
        on = np.isin(ids,list(reached))
        off = (~on)&(stats[ids,cv.CC_STAT_AREA]>95)
        if not off.any():
            break
        distances,neighbors = cKDTree(points[on]).query(points[off])
        j = distances.argmin()
        if distances[j] > P*.98:
            break
        a,b = points[on][neighbors[j]]/P+origin,points[off][j]/P+origin
        d = b-a
        bend = np.array([-d[1],d[0]])*.17
        curve(bridges,[a-d*.28,a+.46*d+bend,b+d*.28],.215)
        reached.add(ids[off][j])
    _,islands = cv.connectedComponents(soften(texture|bridges))
    keep = islands[lab==root][0]
    assert keep
    nets[n] |= (islands==keep).astype('uint8')
    print(n,len(reached)-1,'joins;',round(((1-texture)&bridges).sum()/P**2,2),'mm² added')

join_hatching('SENSE',[
    (117.4,139.4),(120.8,137.6),(128,137.6),(130.7,140.8),(136.2,140.9),
    (137.5,139.1),(141.6,139.4),(144,140.2),(157.8,141.1),(161,143.7),
    (167.5,146.5),(173.5,146.2),(173.1,149.1),(171.6,151.8),(166,152.45),
    (162.1,152.48),(159.1,150.6),(158,150.24),(148,150.46),(144,150.48),
    (136,150.58),(132.7,149.12),(129,147.64),(127,148.75),(125.8,151.4),
    (121.4,151.6),(118.3,150.36),(117.85,149.24),(118.4,145.4)],(157.7,148.35))
join_hatching('DRIVE',[
    (179.3,145),(182,144.1),(186.9,144.7),(187.8,147.4),(187.3,150.1),
    (186,153.65),(180,153.68),(177.9,152.9),(179.15,149.3)],(182.12,149.33))

def stroke(n,*points):
    curve(nets[n],points,.215)

stroke('SENSE',(157.7,148.35),(157.47,149.29),(156.92,149.93),(157.5,150.33),
       (158.52,150.81),(158.93,151.44),(157.84,152.76),(157,153.65))
stroke('SENSE',(157,153.65),(156.4,153.54),(155.55,153.6),(154.6,153.85))
stroke('GND',(154.6,155.35),(155.33,155.22),(156.14,155.37),(157,155.55))
stroke('GND',(157,155.55),(157.42,156.02),(157.31,156.81),(156.64,158.05),(156.5,158.9))
stroke('AIN',(159.1,154.6),(159.81,154.09),(160.57,153.67),(160.94,154.14),
       (161.06,155.67),(161.14,156.82),(160.7,157.8),(159.86,158.96),(159.7,160.4))
stroke('VCC',(162.2,157.8),(162.45,158.36),(162.57,159.58),(163,161.2))
stroke('VCC',(162.2,157.8),(162,156.53),(161.66,155.23),(162.57,154.82),
       (163.96,153.67),(165.61,153.25),(167.15,153.19),(168.33,153.38),(169.25,154.65))
stroke('DRIVE',(182.12,149.33),(181.98,150.36),(181.56,151.84),(180.61,153.16),
       (179.52,153.73),(177.18,153.55),(174.4,153.82),(172.34,154.21),(170.75,154.65))

live = blank()
for n,a in nets.items():
    assert not (grow(a,.20)&live).any(),n
    live |= a
roi[:] = soften((original & (1-grow(live,.225))) | live)

# Leave a small black mask collar over each escape and cover non-contact nets.
cover = grow(lands,.25)
for n in ('GND','VCC','AIN'):
    cover |= grow(nets[n],.18)
cover = cv.morphologyEx(cover,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(13,13)))

def xy(p):
    return f'X{round(p[0]*1e6)}Y{round((217-p[1])*1e6)}'

def gerber(function):
    return ['G04 Durer / Burin *','%FSLAX46Y46*%','%MOMM*%',f'G04 #@! TF.FileFunction,{function}*',
            'G04 #@! TF.FilePolarity,'+('Negative' if 'mask' in function else 'Positive')+'*',
            '%ADD10C,0.100000*%','%LPD*%','G01*','D10*']

def regions(g,a,offset=(0,0),dark=True):
    contours,hierarchy = cv.findContours(a,cv.RETR_TREE,cv.CHAIN_APPROX_SIMPLE)
    levels = []
    depth = []
    for c,(_,_,_,parent) in zip(contours,hierarchy[0]):
        i = 0 if parent<0 else 1+depth[parent]
        depth.append(i)
        if i==len(levels):
            levels.append([])
        p = cv.approxPolyDP(c,.64,True).reshape(-1,2)
        if len(p)>2:
            levels[i].append(p)
    for i,level in enumerate(levels):
        g.append('%LPD*%' if dark != bool(i%2) else '%LPC*%')
        for p in level:
            coords = [f'X{u}Y{v}' for u,v in
                      ((p+[offset[0]*P,(offset[1]-217)*P])*[1000000//P,-1000000//P]).tolist()]
            g.extend(['G36*',coords[0]+'D02*'])
            g.extend(q+'D01*' for q in coords[1:])
            g.extend([coords[0]+'D01*','G37*'])

# A shallow bow on each edge and rounded corners evoke the plate impression.
def perimeter():
    q = []
    for c,start,end in [((3.4,3.4),180,270),((316.6,3.4),270,360),
                        ((316.6,213.6),0,90),((3.4,213.6),90,180)]:
        t = np.deg2rad(np.linspace(start,end,27))
        q.append(np.array(c)+3*np.stack([np.cos(t),np.sin(t)],axis=1))
    path = []
    for j,arc in enumerate(q):
        path.extend(arc)
        a,b = arc[-1],q[(j+1)%4][0]
        normal = np.array([(0,-1),(1,0),(0,1),(-1,0)][j])
        for t in np.linspace(0,1,161)[1:-1]:
            path.append(a+t*(b-a)+normal*(.4*np.sin(np.pi*t)**2))
    return [xy(p) for p in path+[path[0]]]

layers = base/'layers'
layers.mkdir(exist_ok=True)
with ZipFile(base/'burin.zip','w',ZIP_DEFLATED) as z:
    def write(name,g):
        file = layers/('burin-'+name)
        file.write_text('\n'.join(g+['M02*','']))
        z.write(file,file.name)
    edge = perimeter()
    outline = [edge[0]+'D02*']+[p+'D01*' for p in edge[1:]]
    write('profile.gm1',gerber('Profile,NP')+outline)
    g = gerber('Copper,L1,Top')
    regions(g,ink)
    write('front.gtl',g)
    g = gerber('Soldermask,Top')+['G36*']+outline+['G37*']
    regions(g,cover,origin,False)
    regions(g,grow(lands,.05),origin)
    write('mask.gts',g)
