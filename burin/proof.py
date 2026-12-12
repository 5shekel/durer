"""Render the actual plots with gerbv, independently of the engraving code."""
from pathlib import Path
import subprocess
import tempfile
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

base = Path(__file__).resolve().parent
def render(layer,x,y,w,h,s):
    with tempfile.TemporaryDirectory() as d:
        out = Path(d)/'plot.png'
        subprocess.run(['gerbv','-x','png','-B','0','-D',str(round(s*25.4)),
                        '-O',f'{x/25.4:.6f}x{(217-y-h)/25.4:.6f}',
                        '-W',f'{(w+.001)/25.4:.6f}x{(h+.001)/25.4:.6f}',
                        '-b','#000000','-f','#FFFFFF','-o',str(out),
                        str(base/'layers'/('burin-'+layer))],check=True)
        a = cv.imread(str(out),0)
        assert a.shape==(h*s,w*s),a.shape
        return (a>80).astype('uint8')

pins = {
    'SENSE':[(157,153.65),(154.6,153.85),(153,148.5)],
    'DRIVE':[(170.75,154.65),(183.3,149.42)],
    'GND':[(157,155.55),(154.6,155.35),(156.5,158.9)],
    'AIN':[(159.1,154.6),(160.7,157.8),(159.7,160.4)],
    'VCC':[(169.25,154.65),(162.2,157.8),(163,161.2)]}
def pos(x,y):
    return round((y-138)*40),round((x-140)*40)

report = []
cu,mask,paste = [render(l,140,138,55,30,40) for l in ['front.gtl','mask.gts','paste.gtp']]
def verify(a):
    _,labels = cv.connectedComponents(a)
    ids = {}
    for n,points in pins.items():
        values = {labels[pos(*p)] for p in points}
        assert len(values)==1 and 0 not in values,(n,values)
        ids[n] = values.pop()
    assert len(set(ids.values()))==5
    return {n:(labels==i).astype('uint8') for n,i in ids.items()}

live = verify(cu)
verify(cv.erode(cu,cv.getStructuringElement(cv.MORPH_ELLIPSE,(5,5))))
assert cv.connectedComponents(paste)[0]==10
assert not (paste & (1-mask)).any()
assert not (paste & (1-cu)).any()
report.append('Gerbv / front crop at 40 samples per mm. Five distinct nets, all endpoints connected.')
report.append('Connectivity retained after 0.05 mm radial erosion. Nine paste islands inside open copper.')
for n,a in live.items():
    dist = cv.distanceTransform(1-(cu-a),cv.DIST_L2,cv.DIST_MASK_PRECISE)
    gap = (dist[a>0].min()-np.sqrt(2))/40
    assert gap>=.15,(n,gap)
    report.append(f'{n}: sampled clearance to other copper >= {gap:.3f} mm')
    for p in pins[n]:
        assert mask[pos(*p)],p
    if n in ('DRIVE','SENSE'):
        report.append(f'  Exposed above y=153 mm: {(a[:600]&mask[:600]).sum()/1600:.2f} mm²')

def colour(a):
    return np.array([[20,24,25],[236,192,108]],np.uint8)[a]

detail = colour(cu & mask)
Image.fromarray(detail).save(base/'detail.png')
for n,c in [('SENSE',(103,234,219)),('DRIVE',(255,119,81))]:
    detail[(live[n]&mask)>0]=c
guide = Image.fromarray(detail)
d = ImageDraw.Draw(guide)
for n,x,col in [('SENSE',153.5,'#67eadb'),('DRIVE',183,'#ff7751')]:
    u = (x-140)*40
    d.text((u,120),n,anchor='mm',font=ImageFont.truetype('DejaVuSans.ttf',44),
           stroke_width=7,stroke_fill='#141819',fill=col)
    d.line((u,158,u,241),fill=col,width=4)
guide.resize((1650,900),Image.Resampling.LANCZOS).save(base/'locator.png')

full = render('front.gtl',0,0,320,217,40)
full[138*40:168*40,140*40:195*40] &= mask
for i in (0,-1):
    assert not full[i].any() and not full[:,i].any()
preview = cv.resize(full*255,(3200,2170),interpolation=cv.INTER_AREA)
palette = np.linspace(*colour([0,1]),256).astype('uint8')
Image.fromarray(palette[preview]).save(base/'front.png')
print('\n'.join(report))
(base/'checks.txt').write_text('\n'.join(report)+'\n')
