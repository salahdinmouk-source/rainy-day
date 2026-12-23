# Draws the Rainy Day typeface: every letter is a few pen strokes on a grid, corners cut.
import sys, math, unicodedata
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
X=dict(a=108,A=150,b=204,B=252,c=300,C=348,d=396,D=450,e=492,E=530)
Y={'0':40,'1':190,'2':362,'3':510,'4':660,'x':475,'y':375,'z':140,'h':268,'v':-145,'w':-60,'p':305,'q':395,'9':-30,'T':610,'U':700,'s':0,'S':85,'k':420,'l':260,'j':170,'i':530,'5':800,'6':870,'7':585,'8':655,'g':120,'f':580}
G={
'A':'a0 a4 e4 e0|a2 e2','B':'a2! a4! D4 D2 z|a2! e2 e0 a0! z','C':'e3 e4 a4 a0 e0 e1','D':'a0! a4! e4^ e0^ z','E':'e4 a4! a0! e0|a2 d2','F':'e4 a4! a0-|a2 d2',
'G':'e3 e4 a4 a0 e0 e2! c2','H':'a0- a4+|e0- e4+|a2 e2','I':'b4 d4|b0 d0|c0 c4','J':'b4 e4! e0 a0 a1','K':'a0- a4+|a2 B2! e4+|B2! e0-','L':'a4+ a0! e0','M':'a0- a4+|e0- e4+|a4 c2 e4','N':'a0- a4+|e0- e4+|a4 e0',
'O':'a0 a4 e4 e0 z','P':'a0- a4! e4 e2 a2','Q':'a0 a4 e4 e0 z|c1 E9','R':'a0- a4! e4 e2 a2|c2 e0-','S':'e3 e4 a4 a2 e2 e0 a0 a1','T':'a4 e4|c0- c4','U':'a4+ a0 e0 e4+','V':'a4+ a1 c0 e1 e4+','W':'a4+ a0|e4+ e0|a0 c2 e0','X':'a4+ e0-|a0- e4+','Y':'a4+ a3 c2 e3 e4+|c2 c0-','Z':'a4 e4! a0! e0',
'0':'a0 a4 e4 e0 z|cp cq','1':'b4 c4! c0|a0 e0','2':'a3 a4 e4 e2 a2 a0! e0','3':'a4 e4 e0 a0|b2 e2','4':'a4+ a2 e2|e4+ e0-','5':'e4 a4! a2! e2 e0 a0 a1','6':'e3 e4 a4 a0 e0 e2 a2','7':'a4 e4! e3 c1 c0-','8':'a0 a4 e4 e0 z|a2 e2','9':'a1 a0 e0 e4 a4 a2 e2',
'a':'ax ex e0-|eh ah a0 e0','b':'a4+ a0|a0! ax! ex e0 z','c':'ey ex ax a0 e0 ez','d':'e4+ e0|e0! a0 ax ex! z','e':'ah eh! ex ax a0 e0','f':'e4 b4 b0-|ax dx','g':'e0 a0 ax ex! ev av','h':'a4+ a0-|ax ex e0-','i':'ax cx! c0|a0 e0|cT cU','j':'bx dx! dv av|dT dU','k':'a4+ a0-|ah Bh! ex|Bh! e0','l':'a4 c4! c0 e0','m':'a0- ax! ex e0-|cx c0-','n':'a0- ax! ex e0-','o':'a0 ax ex e0 z','p':'av- ax! ex e0 a0','q':'ev- ex! ax a0 e0','r':'a0- ax! ex ey','s':'ex ax ah eh e0 a0','t':'bf b0 e0|ax ex','u':'ax a0 e0|ex e0-','v':'ax ay c0 ey ex','w':'ax a0 e0 ex|cx c0','x':'ax e0|a0 ex','y':'ax a0 e0|ex ev av','z':'ax ex! a0! e0','ı':'ax cx! c0|a0 e0',
'.':'P1. P2.','·':'cp cq','•':'cp cq','…':'as aS|cs cS|es eS',',':'cS cw','!':'c4+ cl|cs cS',':':'P1. P2.|Q1. Q2.',';':'cS cw|Q1. Q2.','?':'a3 a4 e4 e2 c2 cl|cs cS',"'":'c4+ ci','"':'b4+ bi|d4+ di','-':'a2 e2','+':'a2 e2|cg cf','=':'ay ey|al el','*':'a2 e2|cg cf|bj di|bi dj','/':'a9 E4+','\\':'E9 a4+','(':'d4 b4 b0 d0',')':'b4 d4 d0 b0','[':'d4 b4! b0! d0',']':'b4 d4! d0! b0','{':'d4 c4 c0 d0|b2 c2','}':'b4 c4 c0 d0|c2 d2','<':'e3 a2 e1','>':'a3 e2 a1','%':'a0 e4|a4 b4 b3 a3 z|d1 e1 e0 d0 z','&':'e0 b3 b4 d4 d3 a1 a0 d0 e2','#':'b0- b4+|d0- d4+|a3 e3|a1 e1','@':'e0 a0 a4 e4 e1 c1 c3 e3','$':'e3 e4 a4 a2 e2 e0 a0 a1|c9 cU','_':'a0 e0','|':'cv c4+','^':'b3 c4 d3','~':'a2 b3 d2 e3','`':'b4+ ci','°':'b4 d4 d3 b3 z','×':'a1 e3|a3 e1','→':'a2 e2|c3 e2 c1','←':'a2 e2|c3 a2 c1','↑':'c0 c4|a2 c4 e2','↓':'c0 c4|a2 c0 e2','€':'e3 e4 b4 b0 e0 e1|ay cy|ap cp','£':'e3 e4 b4 b0|a0 e0|a2 d2'}
G.update({'–':G['-'],'—':G['-'],'−':G['-'],'‘':G["'"],'’':G["'"],'“':G['"'],'”':G['"'],'«':'c3 a2 c1|e3 c2 e1','»':'a3 c2 a1|c3 e2 c1'})
def marks(up):
    lo,hi=('5','6') if up else ('7','8')
    return {'\u0300':f'b{hi} C{lo}','\u0301':f'd{hi} B{lo}','\u0302':f'b{lo} c{hi} d{lo}','\u0308':f'b{lo} b{hi}|d{lo} d{hi}','\u0303':f'a{lo} b{hi} d{lo} e{hi}','\u030a':f'B{lo} B{hi} C{hi} C{lo} z','\u0327':'c0 cv av'}
for ch in 'àâäáãåçéèêëíìîïñóòôöõúùûüýÿÀÂÄÁÃÅÇÉÈÊËÍÌÎÏÑÓÒÔÖÕÚÙÛÜÝŸ':
    base,m=unicodedata.normalize('NFD',ch); G[ch]=G['ı' if base=='i' else base]+'|'+marks(ch.isupper())[m]
def strokes(spec,w):
    for part in spec.split('|'):
        pts=[];closed=False
        for t in part.split():
            if t=='z': closed=True;continue
            if t[0] in 'PQ': pts.append((242 if t[1]=='1' else 358,58 if t[0]=='P' else 420,''));continue
            y=Y[t[1]]
            f=t[2:]
            if '+' in f: y=700+(0)
            if '-' in f: y=(0 if t[1]=='0' else -185)
            pts.append((X[t[0]],y,f))
        yield pts,closed
def cut(pts,closed):
    out=[];n=len(pts)
    for i,(x,y,f) in enumerate(pts):
        if (not closed and i in(0,n-1)) or '!' in f: out.append((x,y));continue
        p,q=pts[i-1],pts[(i+1)%n]
        a=(p[0]-x,p[1]-y);b=(q[0]-x,q[1]-y)
        if (a[0]==0)==(b[0]==0) or (a[0] and a[1]) or (b[0] and b[1]): out.append((x,y));continue
        k=130 if '^' in f else 62
        for v in(a,b):
            L=math.hypot(*v);s=min(k,L*.45);out.append((x+v[0]/L*s,y+v[1]/L*s))
    return out
def side(p,closed,h):
    n=len(p);r=[]
    for i in range(n):
        ds=[]
        for j,k in((i-1,i),(i,i+1)):
            if not closed and(j<0 or k>=n):continue
            a,b=p[j%n],p[k%n];L=math.hypot(b[0]-a[0],b[1]-a[1]);ds.append((-(b[1]-a[1])/L,(b[0]-a[0])/L))
        if len(ds)==1: r.append((p[i][0]+ds[0][0]*h,p[i][1]+ds[0][1]*h));continue
        (ax,ay),(bx,by)=ds;c=1+ax*bx+ay*by
        if c<.45: r+= [(p[i][0]+ax*h,p[i][1]+ay*h),(p[i][0]+bx*h,p[i][1]+by*h)]
        else: r.append((p[i][0]+(ax+bx)/c*h,p[i][1]+(ay+by)/c*h))
    return r
def area(c): return sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(c,c[1:]+c[:1]))
FLAT=.86  # flat strokes are thinner than upright ones, because the eye sees them as heavier
def glyph(spec,w):
    pen=TTGlyphPen(None)
    def put(c,cw):
        if (area(c)<0)!=cw:c=c[::-1]
        c=[(round(x),round(y*FLAT)) for x,y in c];pen.moveTo(c[0])
        for q in c[1:]:pen.lineTo(q)
        pen.closePath()
    for pts,closed in strokes(spec,w):
        p=[(x,y/FLAT) for x,y in cut(pts,closed)]
        if closed:
            s=[side(p,True,w/2),side(p,True,-w/2)];s.sort(key=lambda c:-abs(area(c)));put(s[0],True);put(s[1],False)
        else: put(side(p,False,w/2)+side(p,False,-w/2)[::-1],True)
    g=pen.glyph()
    if g.numberOfContours>0:g.flags[0]|=0x40
    return g
def build(path,style,w):
    names={c:'u%04X'%ord(c) for c in G};order=['.notdef','space']+list(dict.fromkeys(names.values()))
    fb=FontBuilder(1000,isTTF=True);fb.setupGlyphOrder(order)
    cm={ord(c):n for c,n in names.items()};cm.update({32:'space',0xA0:'space',0x202F:'space',0x2009:'space'});fb.setupCharacterMap(cm)
    gl={names[c]:glyph(s,w) for c,s in G.items()};gl['.notdef']=glyph('a0! a4! e4! e0! z',w);gl['space']=TTGlyphPen(None).glyph()
    fb.setupGlyf(gl);fb.setupHorizontalMetrics({n:(600,gl[n].xMin if hasattr(gl[n],'xMin') and gl[n].numberOfContours else 0) for n in order})
    fb.setupHorizontalHeader(ascent=940,descent=-240)
    fb.setupNameTable(dict(familyName='Rainy Day',styleName=style,uniqueFontIdentifier='RainyDay-'+style,fullName='Rainy Day '+style,psName='RainyDay-'+style,version='Version 1.0'))
    b=style=='Bold'
    fb.setupOS2(sTypoAscender=940,sTypoDescender=-240,sTypoLineGap=0,usWinAscent=940,usWinDescent=240,usWeightClass=700 if b else 400,sxHeight=515,sCapHeight=700,fsSelection=0x20 if b else 0x40)
    fb.setupPost(isFixedPitch=1);fb.font['head'].macStyle=1 if b else 0;fb.save(path)
d=sys.argv[1];build(d+'/box.ttf','Regular',92);build(d+'/box-bold.ttf','Bold',124);print(len(G),'letters')
