"""Direct RS-274X writer. Coordinates in mm on the face, from upper left."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import cv2 as cv
import numpy as np
from scipy.interpolate import CubicSpline

base = Path(__file__).resolve().parent
P = 40
W,H = 320*P,217*P
origin = np.array([140,138])
shape = (30*P,55*P)
def px(p):
    return np.rint((np.array(p)-origin)*P).astype(np.int32)

def grow(a,r):
    n = round(r*P)
    return cv.dilate(a,cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*n+1,)*2))

def curve(a,points,w):
    p = np.array(points)
    t = np.r_[0,np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
    line = CubicSpline(t,p,bc_type='natural')(np.linspace(0,t[-1],int(t[-1]*P)+2))
    cv.polylines(a,[px(line)],False,1,round(w*P)-1)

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

# Land centres: all parts fitted on the face. Rounded toes and heels.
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

def land(a,x,y,w,h):
    d = np.array([max(w-h,0),max(h-w,0)])/2
    cv.line(a,px([x,y]-d),px([x,y]+d),1,round(min(w,h)*P))

lands = blank()
nets = {n:blank() for n,*_ in pads.values()}
for n,x0,y0,w,h in pads.values():
    land(lands,x0,y0,w,h)
    land(nets[n],x0,y0,w,h)

# Short collector strokes in two shaded bands; retain the actual connected
# hatch marks from the scan instead of filling an electrode outline.
for n,c,r,pts in [
    ('SENSE',(153.6,148.1),(5.65,2.7),
     [(149.2,148.42),(151,148.34),(153,148.52),(155.6,148.45),(158,148.32)]),
    ('DRIVE',(182.9,149.25),(4.85,4.76),
     [(179.2,149.33),(181,149.23),(183.3,149.42),(185.4,149.35),(186.7,149.22)])]:
    window = blank()
    cv.ellipse(window,px(c),tuple(np.rint(np.array(r)*P).astype(int)),0,0,360,1,-1)
    seed = blank()
    curve(seed,pts,.18)
    texture = soften((original & window) | seed)
    _,lab = cv.connectedComponents(texture)
    keep = lab[tuple(px(pts[2])[::-1])]
    assert keep
    nets[n] |= (lab==keep).astype('uint8')

def stroke(n,*points):
    curve(nets[n],points,.19)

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
    assert not (grow(a,.24)&live).any(),n
    live |= a
roi[:] = soften((original & (1-grow(live,.225))) | live)

# Leave a small black mask collar over each escape and cover non-contact nets.
cover = grow(lands,.32)
for first,last in [('Q1.G','Q1.S'),('Q1.G','Q1.D'),('Q1.S','Q1.D'),
                   ('R1.1','R1.2'),('R2.1','R2.2'),('R3.1','R3.2')]:
    cv.line(cover,px(pads[first][1:3]),px(pads[last][1:3]),1,round(1.14*P))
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

def flashes(g,adjust,wire=True):
    g.append('%LPD*%')
    for i,(ref,(_,x,y,w,h)) in enumerate(pads.items(),11):
        if not wire and ref.startswith('J'):
            continue
        aperture = f'C,{w+adjust:.3f}' if w==h else f'O,{w+adjust:.3f}X{h+adjust:.3f}'
        g.extend([f'%ADD{i}{aperture}*%',f'D{i}*',xy((x,y))+'D03*'])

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
    flashes(g,0)
    write('front.gtl',g)
    g = gerber('Soldermask,Top')+['G36*']+outline+['G37*']
    regions(g,cover,origin,False)
    flashes(g,.08)
    write('mask.gts',g)
    g = gerber('Paste,Top')
    flashes(g,-.04,False)
    write('paste.gtp',g)
