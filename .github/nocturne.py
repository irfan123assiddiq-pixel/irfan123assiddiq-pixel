"""Render the observatory and the note. All inputs are local except GitHub's calendar and language sample."""
import math, random
from html import escape
from pathlib import Path

def template(name):
    return Path(__file__).with_name(name+'.template.svg').read_text(encoding='utf-8')

def daily(quote):
    quote=escape(quote)
    return template('quote').replace('<!--QUOTE-->',f'<text x="600" y="124" fill="#fff" font-family="Georgia,serif" font-style="italic" text-anchor="middle" font-size="32">{quote}</text>')

def panel(languages, weeks, total, active, best, peak):
    s=[]
    a=s.append
    def label(x,y,v,z,ff='serif',c='#eee',spacing=0):
        a(f'<text x="{x}" y="{y}" text-anchor="middle" fill="{c}" font-family="{ff}" font-size="{z}" letter-spacing="{spacing}">{escape(str(v))}</text>')
    def line(d,c='#aaa',w=1):
        a(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}"/>')
    def star(x,y,size,shine=False):
        a(f'<g transform="translate({x} {y}) scale({size/10:.2f})">')
        if shine:
            a('<animate attributeName="opacity" values="1;.46;1" dur="5s" repeatCount="indefinite"/>')
        a('<path d="M0 -12Q1 -1 10 0Q1 1 0 12Q-1 1 -10 0Q-1 -1 0 -12" fill="white"/></g>')
    items=sorted(languages.items(),key=lambda it:(-it[1],it[0]))
    n=sum(languages.values())
    for j,(name,count) in enumerate(items[:3]):
        v=count/n
        x=298+(j-(min(len(items),3)-1)*.5)*174
        a(f'<g transform="translate({x} 0)">')
        # Three tracery windows. The fill rises along a linear scale.
        roof=88 if j==1 else 114
        d=f'M-60 321V205Q-60 {roof+48} 0 {roof}Q60 {roof+48} 60 205V321Z'
        a(f'<clipPath id="arch{j}"><path d="{d}"/></clipPath>')
        a(f'<g clip-path="url(#arch{j})">')
        a(f'<rect x="-60" y="{321-(321-roof)*v:.2f}" width="120" height="240" fill="#dedede"/>')
        for q in range(-10,11):
            for k in [1,-1]:
                line(f'M-64 {q*35+200}l128 {k*146}','#737373',.65)
        for k in [-1,1]:
            line(f'M{30*k} 321V166M{59*k} 245q0 -33 {-29*k} -53q{-30*k} 20 {-30*k} 53','#111',5)
            line(f'M{30*k} 321V166M{59*k} 245q0 -33 {-29*k} -53q{-30*k} 20 {-30*k} 53','#aaa')
        line('M0 321V191','#111',6)
        line('M0 321V191','#aaa')
        a('</g>')
        line(d,'white',1.5)
        line(f'M-69 321V205Q-69 {roof+43} 0 {roof-9}Q69 {roof+43} 69 205V321M-75 322H75M-80 327H80','#898989')
        for k in [-69,69]:star(k,206,8)
        star(0,roof-8,9)
        cy=roof+58
        a(f'<circle cy="{cy}" r="30" fill="#080808" stroke="#ccc"/>')
        for u in range(8):
            a(f'<circle cy="{cy-15}" r="10" fill="none" stroke="#aaa" transform="rotate({u*45} 0 {cy})"/>')
        star(0,cy,13,True)
        label(0,362,f'{round(100*v)}%',32)
        label(0,391,name if len(name)<=15 else name[:14]+'…',min(20,225/max(1,len(name))),'monospace')
        a('</g>')
    # Each active day is a point, ordered in time from left to right.
    days=[day for week in weeks for day in week if day>=0]
    points=[(i,lv) for i,lv in enumerate(days) if lv]
    rng=random.Random(37)
    for _ in range(196):
        x,y=rng.randint(631,1133),rng.randint(104,265)
        a(f'<circle cx="{x}" cy="{y}" r="{rng.choice([.5,.75,1])}" fill="#575757"/>')
    coords=[]
    for j,(idx,level) in enumerate(points):
        # Spread neighbouring dates horizontally. Size encodes daily activity.
        x=643+round(j*478/(len(points)-1)) if len(points)>1 else 882
        y=183+int(53*math.sin(j*1.87+.9)+19*math.cos(j*.74))
        coords.append((x,y,level))
    if coords:
        line('M'+' '.join(f'{x},{y}' for x,y,_ in coords),'#8f8f8f',.8)
        for j,(x,y,level) in enumerate(coords):
            r=(3+level*3)*min(1,math.sqrt(24/len(coords)))
            if level>=3:
                a(f'<circle cx="{x}" cy="{y}" r="{r+3:.1f}" fill="none" stroke="#666" stroke-width=".8"/>')
            star(x,y,r,j%3==0)
    else:label(882,190,'No active days yet',24)
    for j,(num,name) in enumerate([(total,'TOTAL'),(active,'ACTIVE DAYS'),(best,'BEST STREAK'),(peak,'DAY PEAK')]):
        x=682+134*j
        label(x,337,num,46)
        label(x,369,name,15,'monospace','#ccc',1)
    return template('sky').replace('<!--STATS-->',''.join(s))

def update_panel(data,records,langs):
    _,best,active,peak,_=records(data)
    weeks=[]
    for week in data['weeks']:
        cells=[-1]*7
        for day in week['contributionDays']:
            cells[day['weekday']]=sum(day['contributionCount']>=v for v in (1,3,6,10))
        weeks.append(cells)
    return panel(langs,weeks,data['totalContributions'],active,best,peak)
