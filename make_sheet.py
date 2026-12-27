"""Whole set on one A4 page, real size (45% of the large templates). Add --blank for no numbers."""
import make_dice as D
from make_dice import *
K=.45; D.TABMAX,D.TABR=5.5,.42
def prep(name):
    V,F,N,tree,num,upv=build(name); V=V*K; net=unfold(V,F,tree); tb=tabs(F,net,tree)
    for f,p in net.items():
        for i in p:
            for j in p: assert abs(abs(p[i]-p[j])-np.linalg.norm(V[i]-V[j]))<1e-6
    return name,F,tree,num,upv,net,tb
def shape(d): return unary_union([pg(p.values()) for p in d[5].values()]+[t[4] for t in d[6]])
def orient(d,maxw):
    U=shape(d); best=None; net,F=d[5],d[1]
    for f in net:
        for i,j in zip(F[f],F[f][1:]):
            z=net[f][j]-net[f][i]
            for q in (0,90):
                a=q-math.degrees(math.atan2(z.imag,z.real)); b=affinity.rotate(U,a,origin=(0,0)).bounds
                if b[2]-b[0]<=maxw and (best is None or b[3]-b[1]<best[0]-1e-3): best=(b[3]-b[1],a,b)
    return best
def draw(c,d,T):
    name,F,tree,num,upv,net,tb=d; net={f:{i:T(z) for i,z in p.items()} for f,p in net.items()}
    for *_,t,_p in tb:
        q=[T(z) for z in t]; c.setFillColorRGB(.9,.9,.92); path(c,q,fill=1,stroke=0)
        c.setStrokeColorRGB(*INK); c.setLineWidth(.18); [c.line(x.real,x.imag,y.real,y.imag) for x,y in zip(q,q[1:])]
    ts={frozenset(t) for t in tree}; te={(t[0],t[2]) for t in tb}
    for e,fs in edges(F).items():
        for f in fs:
            z=[net[f][i] for i in e]; fold=frozenset(fs) in ts or (f,e) in te
            c.setStrokeColorRGB(*(GREY if fold else INK)); c.setLineWidth(.15 if fold else .18); c.setDash([1,.8] if fold else [])
            c.line(z[0].real,z[0].imag,z[1].real,z[1].imag)
            if frozenset(fs) in ts: break
    c.setDash([])
    for i,(f,g,e,t,_) in enumerate(sorted(tb,key=lambda t:(-round(T(t[3][0]).imag/7),T(t[3][0]).real))):
        L=chr(97+i); q=[T(z) for z in t]; c.setFillColorRGB(*INK); drawnum(c,L,sum(q)/4,q[0]-q[1]+q[3]-q[2] if 0 else (q[0]+q[3]-q[1]-q[2]),2.3,False)
        z=[net[g][v] for v in e]; m=sum(z)/2
        if name=='d20':  # slide letters toward a corner, clear of the number
            s=F[g]; j=next(j for j in range(3) if {s[j],s[(j+1)%3]}==e); m=net[g][s[j]]*.74+net[g][s[(j+1)%3]]*.26
        ce=sum(net[g].values())/len(net[g]); n=(z[1]-z[0])*1j; n/=abs(n)
        if (n*(ce-m).conjugate()).real<0: n=-n
        c.setFillColorRGB(*GREY); drawnum(c,L,m+n*1.15,n,1.7,False)
    for f,s in enumerate(F): facenums(c,name,s,net[f],num and num[f],upv and upv[f],SIZE[name]*K*(.92 if name=='d20' else 1))
dice={n:prep(n) for n in ('d4','d6','d8','d10','d12','d20')}
if not BLANK: dice['d100']=prep('d100')
second='d10' if BLANK else 'd100'
cols=[['d6','d8','d4'],['d10',second,'d12','d20']]
out='dnd-paper-dice-one-page'+('-blank' if BLANK else '')+'.pdf'
c=canvas.Canvas(os.path.join(OUT,out),invariant=1,pagesize=(W*mm,H*mm)); c.setTitle('DnD paper dice - one page, real size'); c.scale(mm,mm); c.setLineJoin(1); c.setLineCap(1)
c.setFillColorRGB(*INK); c.setFont('Helvetica-Bold',6); c.drawString(12,279,'D&D paper dice, real size')
c.setFont('Helvetica',3)
c.drawString(12,273.5,'Print at 100% / "Actual size".'); c.drawString(12,269.5,'Cut the solid lines, score and fold the dashed lines away from you, glue each tab behind the edge with the same letter.')
top,bot=264,20; placed=[]
for x,names in zip((57,153),cols):
    os=[orient(dice[n],92) for n in names]; gap=(top-bot-sum(o[0]+6 for o in os))/len(os); assert gap>=0; y=top; print(names,'gap %.1f'%gap)
    for i,(n,(h,a,b)) in enumerate(zip(names,os)):
        lab=n if not(BLANK and n=='d10') else ('d10','d10 (for the d100)')[i]
        c.setFillColorRGB(*INK); c.setFont('Helvetica-Bold',4); c.drawString(x-45,y-4,lab); y-=6
        k=complex(math.cos(math.radians(a)),math.sin(math.radians(a))); off=complex(x-(b[0]+b[2])/2,y-b[3]); T=lambda z,k=k,off=off:z*k+off
        draw(c,dice[n],T); p=affinity.translate(affinity.rotate(shape(dice[n]),a,origin=(0,0)),off.real,off.imag)
        B=p.bounds; assert B[0]>8 and B[2]<202 and B[1]>=19; assert all(p.distance(q)>3 for q in placed); placed.append(p)
        print('  ',n,'%.0f x %.0f'%(b[2]-b[0],h)); y-=h+gap
c.setStrokeColorRGB(*INK); c.setLineWidth(.25); c.line(12,12,62,12); c.line(12,10.5,12,13.5); c.line(62,10.5,62,13.5)
c.setFillColorRGB(*INK); c.setFont('Helvetica',3); c.drawString(65,11,'This line must measure 50 mm.')
c.save(); print(out)
