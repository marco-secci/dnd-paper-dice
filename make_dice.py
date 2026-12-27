"""Large templates, one die per A4 page. Add --blank for no numbers."""
import sys, os, numpy as np, itertools, random, math
from scipy.spatial import ConvexHull
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import affinity
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
random.seed(4)
TABMAX,TABR=9,.36
W,H=210,297; P=(1+5**.5)/2
def poly(V,size):
    """faces (ccw from outside), scaled so opposite faces are `size` mm apart"""
    V=np.array(V,float); hull=ConvexHull(V); g={}
    for s,e in zip(hull.simplices,hull.equations): g.setdefault(tuple(np.round(e,5)+0.),set()).update(s)
    F=[];N=[]
    for e,s in g.items():
        n=np.array(e[:3]); s=list(s); c=V[s].mean(0); u=V[s[0]]-c; u/=np.linalg.norm(u); w=np.cross(n,u)
        s.sort(key=lambda i:math.atan2((V[i]-c)@w,(V[i]-c)@u)); F.append(s); N.append(n)
    N=np.array(N); d=-max(k[3] for k in g)
    return V*size/(2*d),F,N
def edges(F):
    m={}
    for f,s in enumerate(F):
        for a,b in zip(s,s[1:]+s[:1]): m.setdefault(frozenset((a,b)),[]).append(f)
    return m
def opp(N): return [int(np.argmin(N@n)) for n in N]
def unfold(V,F,tree):
    adj={}
    for a,b in tree: adj.setdefault(a,[]).append(b); adj.setdefault(b,[]).append(a)
    def flat(f):
        p=V[F[f]]; u=p[1]-p[0]; u=u/np.linalg.norm(u); n=np.cross(p[1]-p[0],p[2]-p[1]); n/=np.linalg.norm(n); w=np.cross(n,u)
        return {i:complex((q-p[0])@u,(q-p[0])@w) for i,q in zip(F[f],p)}
    r=tree[0][0]; out={r:flat(r)}; st=[r]
    while st:
        f=st.pop()
        for g in adj[f]:
            if g in out: continue
            a,b=set(F[f])&set(F[g]); L=flat(g); k=(out[f][b]-out[f][a])/(L[b]-L[a])
            out[g]={i:out[f][a]+k*(z-L[a]) for i,z in L.items()}; st.append(g)
    assert len(out)==len(F); return out
def pg(zs): return Polygon([(z.real,z.imag) for z in zs])
def tabs(F,net,tree):
    E=edges(F); ts={frozenset(t) for t in tree}; cut=[(e,f) for e,f in E.items() if frozenset(f) not in ts]
    faces=[pg(net[f].values()) for f in net]; body=unary_union(faces)
    assert abs(body.area-sum(p.area for p in faces))<1e-3*body.area,'net overlaps'
    opts=[]
    for e,fs in cut:
        o=[]
        for ang in (55,42,30):
            for f in fs:
                s=F[f]; i=next(i for i in range(len(s)) if {s[i],s[(i+1)%len(s)]}==e)
                a,b=net[f][s[i]],net[f][s[(i+1)%len(s)]]; L=abs(b-a); u=(b-a)/L; d=min(TABMAX,TABR*L); q=d/math.tan(math.radians(ang))
                if 2*q>.85*L: q=.425*L; d=q*math.tan(math.radians(ang))
                T=[a,a+u*(q-1j*d),b+u*(-q-1j*d),b]; p=pg(T)
                if p.intersection(body).area<.05: o.append((f,[g for g in fs if g!=f][0],e,T,p))
        assert o,'no tab room'; opts.append(o)
    opts.sort(key=len)
    def go(i,ch):
        if i==len(opts): return ch
        for o in opts[i]:
            if all(o[4].intersection(c[4]).area<.02 for c in ch):
                r=go(i+1,ch+[o])
                if r is not None: return r
    r=go(0,[]); assert r is not None,'tabs clash'; return r
def ring(R,nb):
    c=[R[0]]
    while len(c)<len(R): c.append(next(x for x in R if x in nb[c[-1]] and x not in c))
    return c
def neighbours(F):
    nb={i:set() for i in range(len(F))}
    for a,b in edges(F).values(): nb[a].add(b); nb[b].add(a)
    return nb
def balance(V,F,N,k):
    """opposite faces sum to k+1, high/low spread evenly around every corner"""
    o=opp(N); pairs=[(i,o[i]) for i in range(k) if i<o[i]]
    inc=[[f for f in range(k) if v in F[f]] for v in range(len(V))]; M=np.array([[f in c for f in range(k)] for c in inc],float); M/=M.sum(1,keepdims=True)
    best=(9e9,None)
    for _ in range(40):
        lo=random.sample(range(1,k//2+1),k//2); x=np.zeros(k)
        for (a,b),n in zip(pairs,lo): 
            if random.random()<.5:a,b=b,a
            x[a]=n;x[b]=k+1-n
        cost=lambda x:((M@x-(k+1)/2)**2).sum()
        c=cost(x); T=1.
        for _ in range(4000):
            y=x.copy(); (a,b),(p,q)=random.sample(pairs,2)
            if random.random()<.4: y[a],y[b]=y[b],y[a]
            else: y[a],y[p]=y[p],y[a]; y[b],y[q]=y[q],y[b]
            d=cost(y); T*=.998
            if d<c or random.random()<math.exp((c-d)/max(T,1e-6)): x,c=y,d
        if c<best[0]: best=(c,x)
    x=[int(v) for v in best[1]]; assert all(x[a]+x[b]==k+1 for a,b in pairs) and sorted(x)==list(range(1,k+1)); return x

def build(name):
    S=45
    if name=='d4':
        V,F,N=poly([(1,1,1),(1,-1,-1),(-1,1,-1),(-1,-1,1)],S); V=V*62/np.linalg.norm(V[0]-V[1])
        return V,F,N,[(0,1),(0,2),(0,3)],None,None
    if name=='d6': V=list(itertools.product((-1,1),repeat=3))
    if name=='d8': V=[tuple(s*(i==j) for j in range(3)) for i in range(3) for s in(1,-1)]
    if name in('d10','d100'):
        A=1.1;c=math.cos(math.pi/5);h=A*(1-c)/(1+c)
        V=[(0,0,A),(0,0,-A)]+[(math.cos(k*math.pi/5),math.sin(k*math.pi/5),h*(-1)**k) for k in range(10)]
    if name=='d12': V=list(itertools.product((-1,1),repeat=3))+[t for a in(1,-1) for b in(1,-1) for t in((0,a/P,b*P),(a/P,b*P,0),(a*P,0,b/P))]
    if name=='d20': V=[t for a in(1,-1) for b in(1,-1) for t in((0,a,b*P),(a,b*P,0),(a*P,0,b))]
    V,F,N=poly(V,S); nb=neighbours(F); o=opp(N); n=len(F); assert n=={'d100':10}.get(name,int(name[1:]))
    if name in('d6','d8'):
        c=ring([f for f in range(n) if f not in(0,o[0])],nb); t=list(zip(c,c[1:]))
        k=1; t.append((c[k] if 0 in nb[c[k]] else c[k+1],0)); m=2; t.append((c[m] if o[0] in nb[c[m]] else c[m+1],o[0])) 
        if name=='d6': t=t[:3]+[(c[1],0),(c[1],o[0])]
    elif name in('d10','d100'):
        a=ring([f for f in range(10) if 0 in F[f]],nb); b=[f for f in range(10) if 1 in F[f]]
        r=a[2]; q=next(x for x in b if x in nb[r]); b=ring(b,nb); i=b.index(q); b=b[i-2:]+b[:i-2] if i>=2 else b[i+3:]+b[:i+3]
        t=list(zip(a,a[1:]))+list(zip(b,b[1:]))+[(r,q)]
        num=[0]*10
        for f,v in zip(a,(1,7,5,3,9)): num[f]=v; num[o[f]]=9-v
        assert sorted(num)==list(range(10))
        return V,F,N,t,[f'{v}0' if name=='d100' else str(v) for v in num],[(0 if 0 in s else 1) for s in F]
    elif name=='d12':
        t=[(0,x) for x in nb[0]]+[(o[0],x) for x in nb[o[0]]]; a=min(nb[0]); t.append((a,min(x for x in nb[a] if x in nb[o[0]])))
    else:
        v=0; w=int(np.argmin(V@V[0])); top=[f for f in range(20) if v in F[f]]; bot=[f for f in range(20) if w in F[f]]
        c=ring([f for f in range(20) if f not in top+bot],nb); t=list(zip(c,c[1:]))+[(f,next(x for x in nb[f] if x in c)) for f in top+bot]
    return V,F,N,t,[str(v) for v in balance(V,F,N,n)],None

BLANK='--blank' in sys.argv
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'pdf'); os.makedirs(OUT,exist_ok=True)
INK=(.1,.1,.13); GREY=(.42,.42,.47); CAP=.718
def drawnum(c,txt,z,up,size,under):
    c.saveState(); c.translate(z.real,z.imag); c.rotate(math.degrees(math.atan2(up.imag,up.real))-90)
    c.setFont('Helvetica-Bold',size); w=c.stringWidth(txt,'Helvetica-Bold',size); c.drawString(-w/2,-CAP*size/2,txt)
    if under: c.rect(-w/2,-CAP*size/2-.17*size,w,.08*size,stroke=0,fill=1)
    c.restoreState()
def facenums(c,name,s,pts,num,upv,size):
    """pts: dict vertex->complex in mm; draws the printed face"""
    if BLANK: return
    ce=sum(pts.values())/len(pts); c.setFillColorRGB(*INK)
    if name=='d4':
        for v in s: drawnum(c,str(v+1),ce+(pts[v]-ce)*.5,pts[v]-ce,size,False)
        return
    if name=='d6': up=(pts[s[0]]+pts[s[1]])/2-ce
    elif upv is not None: up=pts[upv]-ce; ce=ce-up*.06
    else: up=pts[s[0]]-ce
    drawnum(c,num,ce,up,size,num in('6','9') and name not in('d6','d8') or num in('60','90'))
SIZE=dict(d4=13,d6=26,d8=18,d10=15,d100=12.5,d12=17,d20=9.8)   # mm font size
INFO=dict(d4=('4 faces','Read the number standing upright at the top point; it is the same on all three visible sides.'),
 d6=('6 faces','Opposite faces add up to 7.'),d8=('8 faces','Opposite faces add up to 9. Bonus: needed for a full D&D set.'),
 d10=('10 faces','Numbered 0-9; a 0 counts as 10. Opposite faces add up to 9.'),
 d100=('percentile die, 10 faces','Roll with the d10: tens from this one, units from the d10. 00 and 0 together = 100.'),
 d12=('12 faces','Opposite faces add up to 13.'),d20=('20 faces','Opposite faces add up to 21.'))
if BLANK:
    INFO={k:(v[0],'Blank faces: write or draw your own.') for k,v in INFO.items()}
    INFO['d10']=('10 faces','Blank faces: write or draw your own. Print this page twice if you also want a d100.')
def path(c,zs,**k):
    p=c.beginPath(); p.moveTo(zs[0].real,zs[0].imag); [p.lineTo(z.real,z.imag) for z in zs[1:]]; p.close(); c.drawPath(p,**k)
def page(c,name):
    V,F,N,tree,num,upv=build(name); net=unfold(V,F,tree); tb=tabs(F,net,tree); print(name,'faces',len(F),'tabs',len(tb))
    assert len(tb)==len(edges(F))-len(F)+1
    # rotate onto page
    U=unary_union([pg(p.values()) for p in net.values()]+[t[4] for t in tb]); best=None
    for a in [math.degrees(math.atan2((net[f][j]-net[f][i]).imag,(net[f][j]-net[f][i]).real)) for f in net for i,j in zip(F[f],F[f][1:])]:
        for q in (0,90):
            b=affinity.rotate(U,q-a,origin=(0,0)).bounds; w,h=b[2]-b[0],b[3]-b[1]
            if w<=188 and h<=192 and (best is None or h<best[0]-1e-3): best=(h,q-a,b)
    h,a,b=best; k=complex(math.cos(math.radians(a)),math.sin(math.radians(a))); off=complex(W/2-(b[0]+b[2])/2,120-(b[1]+b[3])/2)
    print('   net %.0f x %.0f mm'%(b[2]-b[0],h))
    T=lambda z:z*k+off; net={f:{i:T(z) for i,z in p.items()} for f,p in net.items()}
    c.saveState(); c.scale(mm,mm); c.setLineJoin(1); c.setLineCap(1)
    # header
    c.setFillColorRGB(*INK); c.setFont('Helvetica-Bold',15); c.drawString(12,267,name)
    c.setFont('Helvetica',4.6); c.drawString(12,258.5,INFO[name][0]); c.setFont('Helvetica',3.5); c.drawString(12,252.5,INFO[name][1])
    y=244
    for s in ('1. Cut along the solid outline, keeping the grey tabs.','2. Score the dashed lines, then fold them all away from you (print stays outside).',
              '3. Glue each tab behind the edge with the same letter. Leave the last face until the end.'):
        c.drawString(12,y,s); y-=5
    # assembled preview (same artwork mapped onto the 3D solid)
    vd=np.array([.35,-.8,.5]); 
    if name=='d4': fs=[f for f in range(4) if 0 in F[f]]; vd=N[fs[0]]+.6*N[fs[1]]+.12*V[0]/np.linalg.norm(V[0])
    vd=vd/np.linalg.norm(vd); r=np.cross(V[0] if name=='d4' else [0,0,1],vd); r/=np.linalg.norm(r); u=np.cross(vd,r); sc=30/(2*np.linalg.norm(V,axis=1).max())
    for f,s in enumerate(F):
        if N[f]@vd<=1e-6: continue
        q=[complex(178+V[i]@r*sc,267+V[i]@u*sc) for i in s]; g=.80+.2*max(0,N[f]@vd)
        c.setFillColorRGB(g,g,g); c.setStrokeColorRGB(*INK); c.setLineWidth(.25); path(c,q,fill=1,stroke=1)
        z=[net[f][i] for i in s]; M=np.array([[t.real,t.imag,1] for t in z[:3]]); X=np.linalg.solve(M,[[t.real,t.imag] for t in q[:3]])
        assert np.linalg.det(X[:2])>0,'mirrored'
        c.saveState(); c.transform(*X.flatten()); facenums(c,name,s,net[f],num and num[f],upv and (upv[f]),SIZE[name]); c.restoreState()
    # tabs
    for _,_,_,t,_ in tb:
        c.setFillColorRGB(.9,.9,.92); c.setStrokeColorRGB(*INK); c.setLineWidth(.25); path(c,[T(z) for z in t],fill=1,stroke=0); q=[T(z) for z in t]; [c.line(x.real,x.imag,y.real,y.imag) for x,y in zip(q,q[1:])]
    c.setFillColorRGB(1,1,1)
    for p in net.values(): path(c,list(p.values()),fill=1,stroke=0)
    ts={frozenset(t) for t in tree}; te={(t[0],t[2]) for t in tb}
    for e,fs in edges(F).items():
        for f in fs:
            z=[net[f][i] for i in e]; fold=frozenset(fs) in ts or (f,e) in te
            c.setStrokeColorRGB(*(GREY if fold else INK)); c.setLineWidth(.2 if fold else .25); c.setDash([1.6,1.2] if fold else [])
            c.line(z[0].real,z[0].imag,z[1].real,z[1].imag)
            if frozenset(fs) in ts: break
    c.setDash([])
    for i,(f,g,e,t,_) in enumerate(sorted(tb,key=lambda t:(-round(T(t[3][0]).imag/15),T(t[3][0]).real))):
        L=chr(97+i); m=T(sum(t)/4); n=(T(t[1])-T(t[0])+T(t[2])-T(t[3])); c.setFillColorRGB(*INK); drawnum(c,L,m,-n,3.4,False)
        z=[net[g][v] for v in e]; m=(z[0]+z[1])/2; ce=sum(net[g].values())/len(net[g]); d=(z[1]-z[0])*1j; d/=abs(d)
        if (d*(ce-m).conjugate()).real<0: d=-d
        c.setFillColorRGB(*GREY); drawnum(c,L,m+d*2.1,d,2.5,False)
    for s,p in ((F[f],net[f]) for f in range(len(F))):
        f=F.index(s); facenums(c,name,s,p,num and num[f],upv and upv[f],SIZE[name])
    # scale check
    c.setStrokeColorRGB(*INK); c.setLineWidth(.25); c.line(12,14,62,14); c.line(12,12.5,12,15.5); c.line(62,12.5,62,15.5)
    c.setFillColorRGB(*INK); c.setFont('Helvetica',3.2); c.drawString(65,12.9,'This line is 50 mm when printed at 100% / "Actual size".')
    c.restoreState(); c.showPage()
if __name__=='__main__':
    c=canvas.Canvas(os.path.join(OUT,'dnd-paper-dice-A4-blank.pdf' if BLANK else 'dnd-paper-dice-A4.pdf'),invariant=1,pagesize=(W*mm,H*mm)); c.setTitle('DnD paper dice - A4 templates')
    for n in ('d4','d6','d8','d10','d12','d20')+(() if BLANK else ('d100',)): page(c,n)
    c.save()
