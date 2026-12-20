#!/usr/bin/env python3
"""The "Elements" design: lays the content rendered by build.py out as finished pages.

Colours and figures follow Oliver Byrne's 1847 edition of Euclid. Every figure is
drawn from the content, so a new Fellow needs no artwork. Styles live in
assets/css/site.css (whole site) and assets/css/inner.css (all pages but the home)
and are edited there directly. Run build.py, not this file.
"""
import re,html,math,os,hashlib
ROOT=os.path.dirname(os.path.abspath(__file__))
R,Y,B,K,W='#c9331f','#f2b530','#15498c','#14151a','#fff'
def src(p): return PAGES[p][1]
def text(h): return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',h))).strip()
def clean(h): return re.sub(r'\s+',' ',h).strip()
def inner(tag,h): return [clean(x) for x in re.findall(rf'<{tag}\b[^>]*>(.*?)</{tag}>',h,re.S)]
def nobr(h): return clean(re.sub(r'<br\s*/?>',' ',h))

# ---------- content ----------
def members(block):
    out=[]
    for li in inner('li',block):
        m=re.match(r'<a href="/fellows/([^/]+)/">(.*?)</a> / (.*?) / (.*)$',li); out.append(m.groups())
    return out
def load(pages):
    """pages: {'about/faq': (title, body html)} as rendered from the export by build.py"""
    global PAGES,F,groups,ROLL,N,TITLE,ABOUT,ADM,TESTS
    PAGES=pages; F=src('fellows')
    parts=re.split(r'<h2>(.*?)</h2>',F); groups=[]
    for name,blk in zip(parts[1::2],parts[2::2]):
        ps=inner('p',blk); groups.append((name,[re.sub(r'</?em>','',p) for p in ps if 'post-nominals' not in p],text([p for p in ps if 'post-nominals' in p][0]).split(':',1)[1].strip(),members(blk)))
    ROLL=groups[-1][3]; N=len(ROLL)
    TITLE={m[0]:name[:-1] for name,_,_,ms in groups[:-1] for m in ms}
    ABOUT=inner('p',src('about')); ADM=src('admission'); TESTS=src('tests')

# ---------- pieces ----------
def curve():
    pts=' '.join(f'{(z+4.5)*100:.0f},{200-190*math.exp(-z*z/2):.1f}' for z in [i/10 for i in range(-45,46)])
    col=lambda a,b:' '.join(f'{(z+4.5)*100:.1f},{200-190*math.exp(-z*z/2):.2f}' for z in [a+(b-a)*i/30 for i in range(31)])
    bands=''.join(f'<polygon class="b{k}" points="{(a+4.5)*100:.0f},200 {col(a,b)} {(b+4.5)*100:.0f},200"/>' for a,b,k in [(-4.5,-3,3),(-3,-2,2),(-2,-1,1),(-1,1,0),(1,2,1),(2,3,2),(3,4.5,3)])
    row=lambda l,f:f'<div class="sc"><b>{l}</b><div>'+''.join(f'<span style="left:{(z+4.5)/9*100:.2f}%">{f(z)}</span>' for z in range(-4,5))+'</div></div>'
    return f'''<figure class="curve" id="curve"><div class="cw"><svg viewBox="0 0 900 200" preserveAspectRatio="none" role="img" aria-label="Normal distribution with the Vertex threshold at 3.75 standard deviations above the mean">{bands}</svg><i style="left:{8.25/9*100:.2f}%"></i><p style="right:{(1-8.25/9)*100:.2f}%"><strong>Vertex, 3.75</strong>156 at sd15<br>160 at sd16</p></div>
{row('Standard deviations',lambda z:('+' if z>0 else '−' if z<0 else '')+str(abs(z)))}{row('IQ, sd15',lambda z:100+15*z)}{row('IQ, sd16',lambda z:100+16*z)}</figure>'''
SOC=[('Mensa',132,'50'),('Intertel',137,'100'),('Colloquy',140,'160'),('Cerebrals',144,'333'),('TNS, OATHS, ISPE',149,'1,000'),('Vertex',160,'11,000'),('Prometheus, Epimetheus',164,'30,000')]
def gap_rarity():  # positions proportional to rarity; right edge = 4 sd (1 in 31,574), band starts at 3 sd (1 in 741)
    at=lambda n:f'calc(7px + {n/31574:.5f}*(100% - 14px))'
    ax=lambda cls,t:f'<div class="row sds {cls}"><div class="e"></div><div class="e"></div><div class="s">'+''.join(f'<span style="left:{at(n)}">{l}</span>' for n,l in t)+'</div><div class="e"></div></div>'
    rows=''.join(f'<div class="row{" us" if n=="Vertex" else ""}"><div class="n">{n}</div><div>{q}</div><div class="track"><i style="left:{at(int(t.replace(",","")))}"></i></div><div class="r">1 in {t}</div></div>' for n,q,t in SOC)
    return f'<div class="gap rar" style="--a:{at(741)}">'+ax('top',((741,'3 sd'),(31574,'4 sd')))+rows+ax('bot',((10000,'1 in 10,000'),(20000,'1 in 20,000'),(30000,'1 in 30,000')))+'</div><p class="key">Positions are proportional to rarity. The yellow band runs from 3 to 4 standard deviations.</p>'
def li(items,cls='',tag='ul'): return f'<{tag} class="{cls}">'+''.join(f'<li><span>{i}</span></li>' if 'steps' in cls else f'<li>{i}</li>' for i in items)+f'</{tag}>'
def disclaimer(h):
    return '<section class="note"><div class="in"><h2>Disclaimer</h2>'+li(inner('li',h.split('Disclaimer')[1]),'plain')+'</div></section>'
def sec(b,cls=''): return f'<section class="sec {cls}"><div class="in">{b}</div></section>'

# ---------- Elements figures: plates after Byrne ----------
def P(cx,cy,r,a): a=math.radians(a); return f'{cx+r*math.cos(a):.1f},{cy-r*math.sin(a):.1f}'
def sector(cx,cy,r,a,b,f): return f'<path d="M{cx},{cy}L{P(cx,cy,r,a)}A{r},{r} 0 {1 if (b-a)%360>180 else 0} 0 {P(cx,cy,r,b)}z" fill="{f}"/>'
def svg(b): return f'<svg viewBox="0 0 360 360" aria-hidden="true">{b}</svg>'
def ring(n,line,dot,me):
    """The society on the day Fellow n was admitted: n points, the newest joined to all before.
    Depends on n only, so a Fellow's figure never changes when later Fellows join."""
    pt=lambda i:P(180,180,150,90-360*i/n).split(',')  # i=0 is the new Fellow, at the top
    b=f'<circle cx="180" cy="180" r="150" fill="none" stroke="{line}" stroke-width="1.2" opacity=".55"/>'
    x,y=pt(0)
    for i in range(1,n): b+='<path d="M{} {}L{} {}" stroke="{}" stroke-width="{}"/>'.format(x,y,*pt(i),line,2.6 if n<8 else 1.6)
    for i in range(1,n): b+='<circle cx="{}" cy="{}" r="{}" fill="{}"/>'.format(*pt(i),8 if n<14 else 5.5,dot)
    return svg(b+f'<circle cx="{x}" cy="{y}" r="13" fill="{me}"/>')
def rays():
    c=[R,B,K,W]; return svg(''.join(sector(20,340,320,90/14*i,90/14*(i+1),c[i%4]) for i in range(14)))
def pyth():
    # Euclid I.47, 3-4-5: a right angle at C, squares on the three sides
    A,Bp=(105,215),(255,215); C=(159,143)
    def sq(p,q,f):
        dx,dy=q[0]-p[0],q[1]-p[1]; return f'<path d="M{p[0]} {p[1]}L{q[0]} {q[1]}L{q[0]+dy} {q[1]-dx}L{p[0]+dy} {p[1]-dx}z" fill="{f}"/>'
    return f'<svg viewBox="20 10 350 360" aria-hidden="true">{sq(A,C,Y)}{sq(C,Bp,B)}{sq(Bp,A,K)}<path d="M{A[0]} {A[1]}L{C[0]} {C[1]}L{Bp[0]} {Bp[1]}z" fill="{W}"/></svg>'
def tri(c1,c2): return f'<svg viewBox="30 40 460 320" aria-hidden="true"><circle cx="186" cy="200" r="148" fill="none" stroke="{c1}" stroke-width="8"/><circle cx="334" cy="200" r="148" fill="none" stroke="{c2}" stroke-width="8"/><path d="M186 200 260 71.8V200z" fill="{K}"/><path d="M334 200 260 71.8V200z" fill="{W}"/><circle cx="260" cy="71.8" r="14" fill="{R}"/></svg>'
def gnomons():  # squares grown from one corner by gnomons: gradation, with Vertex (red) second from the top
    return svg(''.join(f'<path d="M15 {345-n}h{n}v{n}h-{n}z" fill="{f}"/>' for n,f in ((330,Y),(264,R),(198,W),(132,K),(66,Y))))
EFIG={'about':('blue',gnomons()),'admission':('red',pyth()),'application':('red',pyth()),'tests':('yellow',rays()),
 'contact':('blue',svg(sector(180,180,150,-32,32,Y)+sector(180,180,150,148,212,Y)+sector(180,180,150,32,148,'#e2553f')+sector(180,180,150,212,328,'#e2553f')+f'<path d="M{P(180,180,176,32).replace(","," ")}L{P(180,180,176,212).replace(","," ")}M{P(180,180,176,-32).replace(","," ")}L{P(180,180,176,148).replace(","," ")}" stroke="#fff" stroke-width="6"/>')),
 'faq':('yellow',svg(sector(140,115,70,0,60,R)+sector(86.8,245,70,180,240,R)+sector(86.8,245,70,0,60,B)+sector(140,115,70,180,240,B)+f'<path d="M0 115H360M0 245H360M39.2 361L188.4 3" stroke="{K}" stroke-width="6"/>')),
 'selection':('ink',svg(sector(180,180,160,90,281,R)+sector(180,180,160,281,450,Y)+f'<path d="M180 20V340" stroke="#fff" stroke-width="4"/>')),
 'gathered':('yellow',tri(B,R)),'lost':('red',svg(f'<circle cx="180" cy="180" r="150" fill="none" stroke="#fff" stroke-width="6" stroke-dasharray="12 22"/><circle cx="180" cy="180" r="14" fill="{Y}"/>'))}
# faq plate: make the transversal pass exactly through both vertices
def faq():
    x1,y1,x2,y2=215,115,139.9,245  # slope 60 degrees
    return svg(sector(x1,y1,66,0,60,R)+sector(x2,y2,66,0,60,R)+sector(x1,y1,66,180,240,B)+sector(x2,y2,66,180,240,B)+f'<path d="M0 {y1}H360M0 {y2}H360M{x1+60.6:.1f} 10L{x2-60.6:.1f} 350" stroke="{K}" stroke-width="6"/>')
EFIG['faq']=('yellow',faq())

def roll_figure(): return svg(''.join(f'<path d="M{P(180,180,150,90-360*i/N).replace(","," ")}L{P(180,180,150,90-360*(i+round(N*.36))/N).replace(","," ")}" stroke="{[Y,"#e2553f","#5f94d8"][i%3]}" stroke-width="1.8"/>' for i in range(N))+''.join(f'<circle cx="{P(180,180,150,90-360*i/N).split(",")[0]}" cy="{P(180,180,150,90-360*i/N).split(",")[1]}" r="6" fill="#fff"/>' for i in range(N)))

STATUE='<figure class="atl"><svg class="bearers" viewBox="20 60 1010 1100" role="img" aria-label="Stone sculpture of seated figures carrying a globe on their shoulders"><image href="/assets/img/statue-photo.webp" width="1050" height="1400"/></svg><figcaption>Rooftop Atlases, former Yugoslav Bank, 1923<br>Republic Square, Belgrade. <a href="https://en.wikipedia.org/wiki/Republic_Square_(Belgrade)#Jugoexport_building">About the building</a></figcaption></figure>'
def head(key,h1,sub='',n=0,pre=''):
    if n:
        g=['blue','yellow','red'][n%3]; l,d,m={'blue':(Y,'#fff',Y),'yellow':(B,K,R),'red':('#fff','#fff',Y)}[g]; fig=ring(n,l,d,m)
    else: g,fig=('ink',roll_figure()) if key=='fellows' else EFIG[key]
    return f'<section class="ph {g}{" person" if n else ""}"><div class="in"><div class="pt">{pre}<h1>{h1}</h1>{f"<p>{sub}</p>" if sub else ""}</div><div class="fig">{fig}</div></div></section>'

# ---------- pages ----------
def form(p,groups):
    s=src(p); fields=re.findall(r'<div class="field">\s*(<label.*?)\n    </div>',s,re.S); out='';i=0
    thanks=clean(re.search(r'class="form-thanks"[^>]*>(.*?)</div>',s,re.S).group(1))
    action=re.search(r'action="([^"]+)"',s).group(1)
    for leg,n in groups:
        out+=f'<fieldset>{f"<legend>{leg}</legend>" if leg else ""}<div class="fs">'
        for f in fields[i:i+n]:
            f=f.replace(' <span class="req">*</span>','' if 'radio' in f else ' <span class="req" aria-hidden="true">*</span>')
            if 'radio-group' in f: f=re.sub(r'<label for="[^"]+">(.*?)</label>',r'<span class="lb" id="g_l">\1</span>',f,count=1).replace('class="radio-group"','class="radio-group" role="radiogroup" aria-labelledby="g_l"')
            out+=f'<div class="field{" wide" if "textarea" in f or "test_s" in f else ""}">{f}</div>'
        i+=n; out+='</div></fieldset>'
    assert i==len(fields),(p,i,len(fields))
    # posts straight to the Google Form; the hidden iframe takes its reply, then the thank-you shows
    return f'''<form class="vx" action="{action}" method="POST" target="gform_target">{out}<p class="send"><button class="btn k" type="submit">Submit</button><span><span class="req">*</span> required</span></p></form>
<iframe name="gform_target" hidden title="hidden"></iframe>
<div class="thanks" tabindex="-1" hidden>{thanks}</div>
<script>{{const f=document.querySelector('form.vx'),t=document.querySelector('.thanks');let sent=false;f.addEventListener('submit',()=>{{sent=true}});document.querySelector('iframe[name=gform_target]').addEventListener('load',()=>{{if(sent){{f.hidden=true;t.hidden=false;t.focus()}}}})}}</script>'''

LABEL={'born':'Born','from':'From','first spoken language':'First spoken language','education':'Education','occupation':'Occupation','bio':'Bio','interests':'Interests','societies':'Societies','url':'Website'}
def person(slug):
    s=re.sub(r'^\s*<div class="prose">|</div>\s*$','',src(slug and 'fellows/'+slug).strip())
    bits=re.split(r'<p><strong[^>]*>\s*('+'|'.join(LABEL)+r'):',s); d=[]
    assert not text(bits[0]),(slug,bits[0])
    for k,v in zip(bits[1::2],bits[2::2]):
        v=re.sub(r'</?strong>','',v); ps=[]
        for p in re.split(r'</?p>',v):
            p=re.sub(r'^(\s|<br\s*/?>)+|(\s|<br\s*/?>)+$','',p)
            if text(p): ps.append(f'<p>{clean(p)}</p>')
        if ps: d.append((k,''.join(ps)))
    return d
def layouts():
    H=head; out={}
    a=ABOUT
    g1,g2=re.split(r'<br>',a[1])
    out['about']=('About',H('about','About',a[3])+sec(f'<p class="big">{a[0]}</p>','lead')+sec(f'<div class="split"><h2>The gap between 3 and 4 standard deviations</h2><div class="tx"><p>{g1}</p><p>{clean(g2)}</p></div></div>{gap_rarity()}')+sec(f'<div class="split"><h2>Two principles</h2><div class="tx"><p>{a[2]}</p><p><a class="go" href="about/faq/index.html">Questions about the society</a></p></div></div>','tint'))
    t=ADM; intro=inner('p',t)[0].replace('/assets/img/distribution.jpg','#curve')
    which=nobr(re.search(r'</ul><br>\s*(.*?)</p>',t,re.S).group(1)).split(' In other words, ')
    sd=nobr(re.search(r'<p>(As of more recent.*?)<h2>',t,re.S).group(1)); st=inner('li',t.split('<ol')[1].split('</ol>')[0])
    mail=nobr(re.search(r'</ol><br>\s*(.*?)</p>',t,re.S).group(1)); old=[p for p in inner('p',t) if p.startswith('For any')][0]
    out['admission']=('Admission',H('admission','Admission',intro)+sec(f'<h2>That translates to the following IQ values</h2><dl class="nums"><div><dt>156</dt><dd>IQ at sd15</dd></div><div><dt>160</dt><dd>IQ at sd16</dd></div><div><dt>1/11,000</dt><dd>{which[0].replace("which is a 1/11,000 rarity","rarity")}</dd></div></dl>{curve()}<div class="two tx"><p>In other words, {which[1]}</p><p>{sd}</p></div>')
      +sec(f'<div class="split"><div><h2>Two steps to the application process</h2><p class="acts"><a class="btn k" href="/admission/application/">Proceed to the online Application Form</a></p></div><div>{li(st,"steps","ol")}<div class="tx"><p>{mail}</p><p>{old}</p></div></div></div>','tint')+disclaimer(t))
    out['admission/application']=('Application',H('application','Application',inner('p',src('admission/application'))[0])+sec(form('admission/application',[('Your scores',1),('About you',5),('How to reach you',6),('Background',7)])+f"<p class='after'>{inner('p',src('admission/application'))[-1]}</p>",'formsec'))
    c=inner('p',src('about/contact'))[0]
    out['about/contact']=('Contact',H('contact','Contact',nobr(c))+sec(form('about/contact',[('Your message',3)]),'formsec'))
    t=TESTS; lead=nobr(re.search(r'<p>(The following.*?)<h2>',t,re.S).group(1)); l1,l2=lead.split(' Vertex (160)',1); rows=''
    for x in inner('li',t.split('Disclaimer')[0]):
        n,s,q=re.match(r'(.*?) - (\d+)\s*(.*)$',x).groups(); q=re.sub(r'^/\s*|^\((.*)\)$',lambda m:m.group(1) or '',q); rows+=f'<tr><th scope="row">{n}</th><td class="s">{s}</td><td>{q[:1].upper()+q[1:] if not q.startswith("sd") else q}</td></tr>'
    disc=nobr(re.search(r'</ul><br>\s*(For any.*?)</p>',t,re.S).group(1)); oth=nobr(re.search(r'<p>(Other prof.*?)<h2>',t,re.S).group(1))
    out['tests']=('Tests',H('tests','Tests',l1)+sec(f'<h2>For Admission</h2><table class="tests"><thead><tr><th>Test</th><th class="s">Score</th><th>Condition</th></tr></thead><tbody>{rows}</tbody></table><div class="two tx"><p>{disc}</p><p>{oth}</p></div>')+sec(f'<p class="big">Vertex (160){l2}</p>','tint')+disclaimer(t))
    ti=''.join(f'<article><h2>{n}</h2>{"".join(f"<p>{p}</p>" for p in ps)}<p>Honorary post-nominals: <b>{po}</b></p><ul>{"".join(f"""<li><a href="/fellows/{m[0]}/">{m[1]}</a><span>{m[2]}, {m[3]}</span></li>""" for m in ms)}</ul></article>' for n,ps,po,ms in groups[:-1])
    lang=''.join(f'<option>{l}</option>' for l in sorted({m[2] for m in ROLL}))
    rr=''.join(f'<li><a href="/fellows/{m[0]}/"><b>{i}</b><span class="nm">{m[1]}{f"<small>{TITLE[m[0]]}</small>" if m[0] in TITLE else ""}</span><span class="lg">{m[2]}</span><span class="pl">{m[3]}</span></a></li>' for i,m in enumerate(ROLL,1))
    g=groups[-1]
    out['fellows']=('Fellows',H('fellows','Fellows',re.sub('</?em>','',inner('p',F)[0]))
      +sec(f'<div class="titles">{ti}</div>')
      +sec(f'<div class="split"><h2>All Fellows</h2><div class="tx"><p>{g[1][0]}</p><p>Honorary post-nominals: <b>{g[2]}</b></p></div></div><div class="find" hidden><label>Find a Fellow<input id="q" type="search" placeholder="Name, language or place" autocomplete="off"></label><label>First spoken language<select id="lg"><option value="">All languages</option>{lang}</select></label><p id="ct" role="status"></p></div><ol class="full" id="full">{rr}</ol><p id="none" hidden>No Fellow matches. <button type="button" id="clr">Clear the search</button></p>','rollsec')+'''<script>{const $=i=>document.getElementById(i),n=s=>s.normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase(),L=[...$('full').children].map(e=>[e,n(e.textContent),e.querySelector('.lg').textContent]);
const f=()=>{let c=0;const q=n($('q').value).split(/\\s+/).filter(Boolean),l=$('lg').value;for(const[e,t,g]of L){const ok=q.every(w=>t.includes(w))&&(!l||g===l);e.hidden=!ok;c+=ok}$('ct').textContent=c===L.length?`${c} Fellows`:`${c} of ${L.length} Fellows`;$('none').hidden=c>0};
document.querySelector('.find').hidden=false;$('q').oninput=$('lg').onchange=f;$('clr').onclick=()=>{$('q').value='';$('lg').value='';f();$('q').focus()};f()}</script>''')
    for i,m in enumerate(ROLL,1):
        d=dict(person(m[0])); sl=m[0]
        facts=''.join(f'<div><dt>{LABEL[k]}</dt><dd>{d[k]}</dd></div>' for k in LABEL if k in d and k not in('bio','interests','societies'))
        long=''.join(f'<section><h2>{LABEL[k]}</h2>{d[k]}</section>' for k in ('bio','interests','societies') if k in d)
        nb=lambda j,w:f'<a class="{w}" href="/fellows/{ROLL[j][0]}/"><small>{"Admitted before" if w=="pv" else "Admitted after"}</small>{ROLL[j][1]}</a>' if 0<=j<N else '<span></span>'
        sub=f'{TITLE[sl]}, n' if sl in TITLE else 'N'
        src_h1=html.escape(PAGES[f'fellows/{sl}'][0])
        out[f'fellows/{sl}']=(src_h1,H('',src_h1,f'{sub}umber {i} in order of admission',n=i,pre='<a class="up" href="/fellows/">All Fellows</a>')+sec(f'<div class="bio"><dl>{facts}</dl><div class="tx">{long}</div></div>')+f'<div class="pn" role="navigation" aria-label="Fellows in order of admission"><div class="in">{nb(i-2,"pv")}{nb(i,"nx")}</div></div>')
    s=src('fellows/distinguished-fellows-selection')
    out['fellows/distinguished-fellows-selection']=('Distinguished Fellows Selection',H('selection','Distinguished Fellows Selection',inner('h2',s)[0],pre='<a class="up" href="/fellows/">All Fellows</a>')+sec(li(inner('li',s),'steps rules','ol')))
    s=src('about/faq'); q=inner('strong',s); an=[clean(x) for x in re.findall(r'</li>\s*</ol>\s*([^<\s].*?)(?=<ol>|</div>)',s,re.S)]; assert len(q)==len(an)==2
    out['about/faq']=('FAQ',H('faq','FAQ')+sec(''.join(f'<div class="split qa"><h2>{x}</h2><div class="tx"><p>{y}</p></div></div>' for x,y in zip(q,an))))
    s=inner('p',src('dedication'))
    out['dedication']=('Dedication',f'<section class="ded solo"><div class="in"><div><h1>Dedication</h1><p>{s[0]}</p><small>{re.sub("</?em>","",s[1])}</small></div>{STATUE}</div></section>')
    s=inner('p',src('we-are-gathered'))[0]
    out['we-are-gathered']=('We are gathered',H('gathered','We are gathered in pursuit of knowledge and applying the gift that we have')+sec(f'<p class="big">{s}</p>','lead'))
    out['404']=('Page not found',H('lost','Page not found',"The page you're looking for doesn't exist or has moved.")+sec('<p class="acts"><a class="btn k" href="/">Return home</a><a class="btn w" href="/fellows/">Fellows</a></p>'))
    return out

# ---------- shared parts and the home page ----------
HEADER=r'''<header><div class="in">
<a class="brand" href="/"><svg viewBox="0 0 30 30" aria-hidden="true"><path d="M15 2 1 27h14z" fill="#15498c"/><path d="M15 2l14 25H15z" fill="#f2b530"/><circle cx="15" cy="4" r="4" fill="#c9331f"/></svg>Vertex Society</a>
<button class="menu" id="menu" aria-expanded="false" aria-controls="nav">Menu</button>
<nav id="nav" aria-label="Main"><a href="/">Home</a><a href="/about/">About</a><a href="/admission/">Admission</a><a href="/fellows/">Fellows</a><a href="/tests/">Tests</a><a href="/about/contact/">Contact</a></nav>
</div></header>'''

FOOTER=r'''<footer><div class="in"><p class="motto" lang="la">Felix qui potest rerum cognoscere causas.</p><p>Fortunate is he, who is able to know the causes of things.</p>
<div class="ft"><p>© 2006–<span id="yr">2026</span> Vertex Society.<br>An International Nonprofit Association.</p>
<ul><li><a href="/about/">About</a></li><li><a href="/admission/">Admission</a></li><li><a href="/fellows/">Fellows</a></li><li><a href="/tests/">Tests</a></li><li><a href="/about/contact/">Contact</a></li><li><a href="/dedication/">Dedication</a></li><li><a href="/about/faq/">FAQ</a></li><li><a href="/fellows/distinguished-fellows-selection/">Distinguished Fellows Selection</a></li></ul></div></div></footer>'''

HOME=r'''<section class="hero sky"><div class="in"><div class="say">
<h1>Order out of chaos.</h1>
<p class="lead">An international society admitting Fellows at or above 160&nbsp;IQ (sd16), a rarity of 1 in 11,000, by professional, standardized, supervised tests of intelligence only.</p>
<p class="acts"><a class="btn k" href="/admission/">Admission</a><a class="btn" href="/fellows/">Meet the Fellows</a></p>
</div></div>
<div class="city"><img src="/assets/img/skyline.webp" width="1840" height="800" alt="Black-and-white view over Manhattan. The spire of the Empire State Building rises above every other building."><i class="tip" aria-hidden="true"></i><p class="tipl"><b>Vertex</b>Latin: the highest point</p></div>
</section>

<section class="def"><div class="in">
<h2>Fellows Society for Exceptionally and Profoundly Gifted (FSEPG), Vertex, is an international nonprofit association gathering individuals with scores above IQ 160 sd16.</h2>
<div class="small"><p>That is a rarity of 1 in 11,000, or 3.75 standard deviations above the mean: as far as intelligence can be reliably measured.</p>
<p>It is one of the very few associations whose members are selected by means of professional, standardized, supervised intelligence tests only, which makes the society entrance claim undoubted as per standards of the scientific community.</p></div>
</div></section>

<section class="curve1"><div class="in"><h2>One in 11,000</h2>
<figure>
<div class="plot" id="plot"><canvas id="cv" role="img" aria-label="Eleven thousand dots arranged as a normal distribution of IQ scores. Exactly one falls at or above 160."></canvas>
<div class="pin" id="pin"></div><p class="tag" id="tag"><b>One Fellow</b>at or above 160</p>
<div class="axis" id="axis"></div></div>
<figcaption class="cap"><span>11,000 people, one dot each, placed by IQ (sd16). Colour changes at every standard deviation.</span><button id="again" type="button">Return to chaos</button></figcaption>
</figure>
</div></section>

<section class="grad"><div class="in">
<div class="hd"><h2>Founded to fill the gap between 3 and 4 standard deviations</h2><p>High-IQ societies often clutter at the same cut-off points. Vertex was founded in the summer of 2006 to provide a finer gradation.</p></div>
<div id="rows"></div>
</div></section>

<section class="vert"><div class="in">
<svg viewBox="0 0 520 372" role="img" aria-label="Euclid's first construction: two overlapping circles meet at the vertex of an equilateral triangle">
<circle cx="186" cy="200" r="148" fill="none" stroke="#15498c" stroke-width="7"/><circle cx="334" cy="200" r="148" fill="none" stroke="#c9331f" stroke-width="7"/>
<path d="M186 200 260 71.8V200z" fill="#14151a"/><path d="M334 200 260 71.8V200z" fill="#fff"/><path d="M186 200h148" stroke="#14151a" stroke-width="7"/>
<circle cx="260" cy="71.8" r="13" fill="#c9331f" stroke="#f2b530" stroke-width="5"/></svg>
<blockquote>{quote}</blockquote>
</div></section>

<section class="join" aria-label="Membership">
<a class="r1" href="/admission/"><h3>Admission</h3><p>Membership is free and open to anyone scoring at or above 3.75 standard deviations above the mean on a professional, standardized test.</p>
<ol class="steps x"><li>Fill in and send the online application form</li><li>Send a signed copy of your score report</li></ol><span class="go">Read more</span></a>
<a class="r2" href="/tests/"><h3>Qualifying tests</h3><p>The professional, standardized tests of intelligence recognized for admission, and the score each requires.</p>
<span class="ts x"><span>WAIS IV<b>156</b></span><span>SB5<b>156</b></span><span>SB4<b>160</b></span><span>CMT-A<b>160</b></span><span>SB L-M<b>176</b></span></span><span class="go">All 14 tests and conditions</span></a>
<a class="r3" href="/fellows/"><h3>Fellows</h3><p>The Fellows of the Vertex Society, listed with their first spoken languages and places of residence.</p>
<div class="x"><div class="dots" id="dots" aria-hidden="true"></div><p style="margin-top:18px"><span data-fellows>{count}</span> Fellows, from Alaska to Singapore.</p></div><span class="go">Read the roll</span></a>
</section>

<section class="ded"><div class="in"><div><p>{dedication}</p><small>{dedication_by}</small></div><figure class="atl"><svg class="bearers" viewBox="20 60 1010 1100" role="img" aria-label="Stone sculpture of seated figures carrying a globe on their shoulders"><image href="/assets/img/statue-photo.webp" width="1050" height="1400"/></svg><figcaption>Rooftop Atlases, former Yugoslav Bank, 1923<br>Republic Square, Belgrade. <a href="https://en.wikipedia.org/wiki/Republic_Square_(Belgrade)#Jugoexport_building">About the building</a></figcaption></figure></div></section>'''

HOME_SCRIPT=r'''<script>
{
const $=i=>document.getElementById(i), LO=32, HI=168, N=11000;
const C={y:'#f2b530',r:'#c9331f',b:'#15498c',k:'#14151a'};
$('yr').textContent=new Date().getFullYear();
$('menu').onclick=e=>e.currentTarget.setAttribute('aria-expanded',$('nav').classList.toggle('open'));
$('axis').innerHTML=[[52,1],[68],[84,1],[100],[116,1],[132],[148,1],[160]].map(([v,o])=>`<span class="${o?'o':''}${v==160?'v':''}" style="left:${(v-LO)/(HI-LO)*100}%">${v}</span>`).join('');
$('rows').innerHTML='<div class="row sds"><div class="e"></div><div class="e"></div><div class="s"><span>2 sd</span><span>3 sd</span><span>4 sd</span></div><div class="e"></div></div>'+
[['Mensa',132,'50'],['Intertel',137,'100'],['Colloquy',140,'160'],['Cerebrals',144,'333'],['TNS, OATHS, ISPE',149,'1,000'],['Vertex',160,'11,000'],['Prometheus, Epimetheus',164,'30,000']]
.map(([n,s,r])=>`<div class="row${n=='Vertex'?' us':''}"><div class="n">${n}</div><div>${s}</div><div class="track"><i style="left:max(8px,${(s-132)/32*96+1.5}%)"></i></div><div class="r">1 in ${r}</div></div>`).join('');
$('dots').innerHTML=Array.from({length:+document.querySelector('[data-fellows]').textContent},(_,i)=>`<i style="background:${[C.y,'#e2553f','#fff','#5f94d8'][(i*7+(i/13|0))%4]}"></i>`).join('');

// Acklam's inverse normal: person i of N sits at their exact quantile
const inv=p=>{const a=[-39.69683028665376,220.9460984245205,-275.9285104469687,138.357751867269,-30.66479806614716,2.506628277459239],b=[-54.47609879822406,161.5858368580409,-155.6989798598866,66.80131188771972,-13.28068155288572],c=[-.007784894002430293,-.3223964580411365,-2.400758277161838,-2.549732539343734,4.374664141464968,2.938163982698783],d=[.007784695709041462,.3224671290700398,2.445134137142996,3.754408661907416];
if(p>.5)return -inv(1-p);if(p<.02425){const q=Math.sqrt(-2*Math.log(p));return(((((c[0]*q+c[1])*q+c[2])*q+c[3])*q+c[4])*q+c[5])/((((d[0]*q+d[1])*q+d[2])*q+d[3])*q+1)}
const q=p-.5,r=q*q;return(((((a[0]*r+a[1])*r+a[2])*r+a[3])*r+a[4])*r+a[5])*q/(((((b[0]*r+b[1])*r+b[2])*r+b[3])*r+b[4])*r+1)};
const Z=Array.from({length:N},(_,i)=>inv((i+.5)/N));
const cv=$('cv'),g=cv.getContext('2d'),still=matchMedia('(prefers-reduced-motion:reduce)').matches;
let P=[],W,H,S,run=0,done=false,late=false;
function layout(){
 W=cv.clientWidth;H=cv.clientHeight;const r=Math.min(devicePixelRatio||1,2);cv.width=W*r;cv.height=H*r;g.setTransform(r,0,0,r,0,0);
 S=Math.sqrt((H-34)*W/(N*.02493*(HI-LO)));const st=new Map();
 P=Z.map(z=>{const q=100+16*z,c=Math.round((q-LO)/(HI-LO)*W/S),k=st.get(c)||0;st.set(c,k+1);const m=Math.abs((LO+(c+.4)*S/W*(HI-LO)-100)/16);
  return{x:c*S,y:H-(k+1)*S,a:Math.random()*W,b:Math.random()*H,d:Math.random()*.35,f:m<1?C.y:m<2?C.r:m<3?C.b:C.k}});
 const v=P[N-1];v.x=(160+2.6-LO)/(HI-LO)*W;
 $('pin').style.left=$('tag').style.left=v.x+'px';
}
function draw(t){
 g.clearRect(0,0,W,H);const s=S*.8;
 for(const f of Object.values(C)){g.fillStyle=f;for(let i=0;i<N-1;i++){const p=P[i];if(p.f!==f)continue;
  let e=Math.min(1,Math.max(0,(t-p.d)/.65));e=e<.5?4*e*e*e:1-Math.pow(-2*e+2,3)/2;g.fillRect(p.a+(p.x-p.a)*e,p.b+(p.y-p.b)*e,s,s)}}
 const v=P[N-1];let e=Math.min(1,Math.max(0,(t-.35)/.65));e=1-Math.pow(1-e,3);
 g.fillStyle=C.r;g.beginPath();g.arc(v.a+(v.x-v.a)*e,v.b+(H-8-v.b)*e,7,0,7);g.fill();
 $('tag').style.opacity=$('pin').style.opacity=t>=1?1:0;
}
function play(asked){const id=++run;done=false;if((still&&!asked)||document.hidden){done=true;late=!still;return draw(1)}
 const t0=performance.now();const f=n=>{if(id!==run)return;const t=Math.max(0,(n-t0-900)/2600);draw(Math.min(1,t));if(t<1)requestAnimationFrame(f);else done=true};requestAnimationFrame(f)}
let lw=0;const ro=new ResizeObserver(()=>{if(cv.clientWidth===lw)return;const first=!lw;lw=cv.clientWidth;layout();first?play():(run++,done=true,draw(1))});ro.observe(cv);
document.addEventListener('visibilitychange',()=>{if(document.hidden&&!done&&P.length){run++;done=true;draw(1)}else if(!document.hidden&&late){late=false;play()}});
$('again').onclick=()=>{for(const p of P){p.a=Math.random()*W;p.b=Math.random()*H}play(true)};
}
</script>'''

INNER_SCRIPT='''<script>document.getElementById('yr').textContent=new Date().getFullYear();document.getElementById('menu').onclick=e=>e.currentTarget.setAttribute('aria-expanded',document.getElementById('nav').classList.toggle('open'))</script>'''

FONTS='''<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Libre+Caslon+Display&family=Libre+Caslon+Text:ital,wght@0,400;0,700;1,400&display=swap">
'''

def css(name):
    # the address changes with the content, so no browser pairs a new page with an old stylesheet
    v=hashlib.sha1(open(f'{ROOT}/assets/css/{name}','rb').read()).hexdigest()[:8]
    return f'<link rel="stylesheet" href="/assets/css/{name}?v={v}">\n'

def document(path,title,main,site_name,meta):
    home=path==''
    top=path if path in ('','about/contact') else path.split('/')[0]
    here=f'/{top}/' if top else '/'
    a,b=HEADER.split('<nav ',1)
    nav=a+'<nav '+b.replace(f'<a href="{here}">',f'<a href="{here}" aria-current="{"page" if top==path else "true"}">')
    def clean_url(m):  # site-root links with the same clean URLs everywhere
        u=m[1]
        if re.match(r'https?:|mailto:|#',u): return m[0]
        return 'href="/'+u.removeprefix('/').removesuffix('index.html')+'"'
    body=re.sub(r'\bhref="([^"]*)"',clean_url,f'{nav}\n<main id="main">\n{main}\n</main>\n{FOOTER}')
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — {site_name}</title>
{meta}
<link rel="icon" href="/assets/img/logo.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/img/touch-icon.png">
{FONTS}{css('site.css')}{css('inner.css')}</head>
<body{'' if home else ' class="inner"'}>
<a class="skip" href="#main">Skip to content</a>
{body}

{HOME_SCRIPT if home else INNER_SCRIPT}
</body>
</html>
'''

def render(pages,site_name,meta):
    """pages: {path: (title, body)}; returns {path: finished html}, plus '404'."""
    load(pages); out={}
    quote=inner('p',src('we-are-gathered'))[0].replace('intelligere','<i>intelligere</i>'); ded=inner('p',src('dedication'))
    home=HOME
    for k,v in (('quote',quote),('dedication',ded[0]),('dedication_by',re.sub('</?em>','',ded[1])),('count',str(N))): home=home.replace('{'+k+'}',v)
    out['']=document('',html.escape(pages[''][0]),home,site_name,meta)
    for path,(title,body) in layouts().items(): out[path]=document(path,title,body,site_name,meta)
    missing=set(pages)-set(out); extra=set(out)-set(pages)-{'404'}
    assert not missing and not extra,f'pages without a layout: {missing}; layouts without a page: {extra}'
    return out
