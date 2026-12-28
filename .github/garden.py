"""Build public activity artwork using the workflow's built-in token."""
import os, json, urllib.request
from pathlib import Path
from datetime import date, datetime, timedelta, timezone

def calendar():
    query = """query($login:String!){
      user(login:$login){
        repositories(first:100, privacy:PUBLIC, isFork:false, ownerAffiliations:[OWNER]){
          nodes{primaryLanguage{name}}
          pageInfo{hasNextPage}
        }
        contributionsCollection{
          contributionCalendar{
            totalContributions weeks{contributionDays{weekday contributionCount}}
          }
        }
      }
    }"""
    data = json.dumps(dict(query=query, variables={'login':os.environ['GITHUB_REPOSITORY_OWNER']})).encode()
    request = urllib.request.Request('https://api.github.com/graphql',data,headers={
      'Authorization':'Bearer '+os.environ['GITHUB_TOKEN'],'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=40) as response:
        result=json.load(response)
    if result.get('errors'):
        raise RuntimeError(result['errors'][0]['message'])
    user = result['data']['user']
    cal = user['contributionsCollection']['contributionCalendar']
    repos = user['repositories']
    from collections import Counter
    if not repos['pageInfo']['hasNextPage']:
        cal['mix'] = dict(Counter(node['primaryLanguage']['name']
                                  for node in repos['nodes'] if node and node['primaryLanguage']))
    return cal

def render(cal,dark):
    bg,fg,snake,colors=(
      ('24213e','fff1dc','ff92b0',['403961','446a79','46958d','6ac69d','adf9cb']) if dark else
      ('f3efff','392957','d63975',['ded8f2','abe1cd','68c6ac','319782','176257']))
    svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 228" role="img">',
         f'<rect width="960" height="228" rx="16" fill="#{bg}"/>']
    def label(x,y,s,size):
        svg.append(f'<text x="{x}" y="{y}" font-family="monospace" font-size="{size}" font-weight="bold" text-anchor="middle" fill="#{fg}">{s}</text>')
    if cal is None:
        label(480,100,'My contribution garden',36)
        label(480,148,'Waiting for the first bloom...',24)
    else:
        weeks=cal['weeks']
        cells={(i,d['weekday']):d['contributionCount'] for i,w in enumerate(weeks) for d in w['contributionDays']}
        active=sum(v>0 for v in cells.values())
        for x,s in zip((160,480,800),[str(cal['totalContributions'])+' contributions',str(active)+' active days','Daily peak '+str(max(cells.values()))]):
            label(x,44,s,23)
        left=480-8*(len(weeks)-1)
        # Follow every active day in chronological columns, reversing with each turn.
        x,y=-1,3
        path=[(x,y)]
        for col in range(len(weeks)):
            x=col
            path.append((x,y))
            rows=[j for j in range(7) if cells.get((x,j))]
            if rows:
                if abs(y-rows[-1])<abs(y-rows[0]):rows.reverse()
                for target in [rows[0],rows[-1]]:
                    while y!=target:
                        y+=1 if target>y else -1
                        path.append((x,y))
        path.append((x+1,y))
        dur=max(10,len(path)*0.105)
        # Leave time for the tail to finish even on short calendars.
        segments = 6
        travel = min(.90, .99 * len(path) / (len(path) + segments - 1))
        for (a,b),v in cells.items():
            color=colors[sum(v>=z for z in (1,3,6,10))]
            svg.append(f'<rect x="{left+16*a-6}" y="{69+16*b}" width="12" height="12" rx="2" fill="#{color}">')
            if v:
                p=path.index((a,b))/len(path)*travel
                svg.append(f'<animate attributeName="opacity" values="1;1;0.13;0.13;1" keyTimes="0;{p:.5f};{p+.003:.5f};0.94;1" dur="{dur}s" repeatCount="indefinite"/>')
            svg.append('</rect>')
        coords=';'.join(f'{left+16*a} {75+16*b}' for a,b in path)
        for i in reversed(range(segments)):
            body=f'<rect x="-7" y="-7" width="14" height="14" rx="4" fill="#{snake}"/>'
            if i==0:
                body+='<path d="M-4 -3h2v4h-2zM2 -3h2v4H2z" fill="#302038"/>'
            # Use a single repeating timeline so the tail stays aligned after a loop.
            pts=coords.split(';')
            vals=';'.join([pts[0]]*i+pts+[pts[-1]]*(segments-i))
            timing=';'.join([f'{j*travel/len(path):.6f}' for j in range(len(path)+segments)]+['1'])
            svg.append(f'<g opacity="{1-i*.11}" transform="translate({pts[0]})">{body}<animateTransform attributeName="transform" type="translate" values="{vals};{pts[-1]}" keyTimes="{timing}" dur="{dur}s" repeatCount="indefinite"/></g>')
        label(480,208,'PAST YEAR  /  GITHUB ACTIVITY',16)
    return '\n'.join(svg+['</svg>'])


def records(cal):
    # All records refer to the same rolling calendar as the snake.
    days=[day['contributionCount'] for week in cal['weeks'] for day in week['contributionDays']]
    best=run=0
    for count in days:
        run=run+1 if count else 0
        best=max(best,run)
    # Allow the current day to remain unfinished.
    current=0
    for count in reversed(days if days[-1] else days[:-1]):
        if not count:break
        current+=1
    return current,best,sum(v>0 for v in days),max(days),sum(days)

def awards(cal,dark):
    bg,fg,muted=('292542','fff6dc','adf9d8') if dark else ('f2edff','382952','42567a')
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 182"><rect width="960" height="182" rx="14" fill="#{bg}"/>']
    if cal:
        current,best,active,peak,total=records(cal)
        goals=[('First sprout',total,1),('Seven days',best,7),('Busy bee',peak,10),('In bloom',active,100)]
    else:
        current=best='–'
        goals=[('First sprout',0,1),('Seven days',0,7),('Busy bee',0,10),('In bloom',0,100)]
    def line(x,y,msg,size,c):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-family="monospace" font-weight="bold" text-anchor="middle" fill="#{c}">{msg}</text>')
    line(480,36,f'Current streak  {current} d    /    Best streak  {best} d',26,fg)
    for i,(name,v,goal) in enumerate(goals):
        x=120+240*i
        c=('#ffbe54' if v>=goal else '#928ba8')
        svg.append(f'<path fill="{c}" transform="translate({x-30} 55) scale(5)" fill-rule="evenodd" d="M2 0H10V1H12V5H11V6H9V7H7V9H10V10H2V9H5V7H3V6H1V5H0V1H2Z M1 2V4H2V2Z M10 2V4H11V2Z"/>')
        line(x,134,name,23,fg)
        line(x,162,('UNLOCKED' if v>=goal else f'{v} / {goal}') if cal else 'PENDING',18,muted)
    return ''.join(svg+['</svg>'])

WIB = timezone(timedelta(hours=7))

def update(data, now=None):
    if now is None:
        now = datetime.now(WIB)
    today = now.astimezone(WIB).date()
    # A fixed rotation keeps every run on the same WIB date identical.
    quotes=[
        "A good first version gives you a better question.",
        "Write the test you wish you had yesterday.",
        "If the bug is shy, give it a smaller place to hide.",
        "Read the error twice. Change one thing.",
        "A clear variable name is a tiny act of kindness.",
        "Make the next step small enough to try today.",
        "The best feature might be a step you can remove."
    ]
    path = Path('README.md')
    original = path.read_bytes().decode('utf-8')
    start, stop = '<!-- note -->', '<!-- /note -->'
    if original.count(start) != 1 or original.count(stop) != 1:
        raise ValueError("Expected exactly one Daily Note section")
    intro, rest = original.split(start)
    _, end = rest.split(stop)
    newline = '\r\n' if '\r\n' in original else '\n'
    quote = quotes[(today - date(2026, 12, 23)).days % len(quotes)]
    from nocturne import daily
    from html import escape
    picture = f'<picture><img width="100%" src="./assets/nocturne/daily.svg" alt="Daily note — {escape(quote)}"></picture>'
    note = intro + start + newline + picture + newline + stop + end
    outputs = {path: note, Path('assets/nocturne/daily.svg'): daily(quote)}
    for mode in ('dark', 'light'):
        for key, func in [('activity', render), ('awards', awards)]:
            outputs[Path(f'assets/{key}-{mode}.svg')] = func(data, mode == 'dark')

    # Render the nocturne panel without touching any of the original art.
    if data.get('mix'):
        from nocturne import update_panel
        outputs[Path('assets/nocturne/calendar.svg')] = update_panel(data, records, data['mix'])
    else:
        print("No complete language sample. Keeping the previous nocturne panel.")
    changed = []
    for target, content in outputs.items():
        raw = content.encode('utf-8')
        if not target.exists() or target.read_bytes() != raw:
            target.write_bytes(raw)
            changed.append(str(target))
    print(f"{today} WIB | {data['totalContributions']} contributions")
    print("Updated: " + ", ".join(changed) if changed else "No changes.")
    return changed

if __name__ == '__main__':
    update(calendar())
