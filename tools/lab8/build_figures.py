"""Generate deterministic architecture and measured load figures for the report."""
from pathlib import Path
import json
import math
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'docs/lab8/figures'
OUT.mkdir(exist_ok=True)
S=2
im=Image.new('RGB',(1200*S,860*S),'white')
draw=ImageDraw.Draw(im)
font=ImageFont.truetype(r'C:\Windows\Fonts\times.ttf',25*S)
bold=ImageFont.truetype(r'C:\Windows\Fonts\timesbd.ttf',28*S)
small=ImageFont.truetype(r'C:\Windows\Fonts\times.ttf',22*S)
ink='#183149'
def text(x,y,value,f=font):
    draw.text((x*S,y*S),value,font=f,fill=ink)
def box(x,y,w,h,title,lines):
    draw.rounded_rectangle((x*S,y*S,(x+w)*S,(y+h)*S),radius=8*S,fill='#eff3f7',outline=ink,width=2*S)
    text(x+15,y+12,'«component»',small)
    text(x+15,y+42,title,bold)
    for i,line in enumerate(lines): text(x+15,y+84+i*31,line)
def arrow(points,label=None,at=None):
    draw.line([(x*S,y*S) for x,y in points],fill=ink,width=3*S)
    a,b=points[-2:]; angle=math.atan2(b[1]-a[1],b[0]-a[0]);length=15
    tri=[b,(b[0]-length*math.cos(angle-.5),b[1]-length*math.sin(angle-.5)),
         (b[0]-length*math.cos(angle+.5),b[1]-length*math.sin(angle+.5))]
    draw.polygon([(x*S,y*S) for x,y in tri],fill=ink)
    if label:text(*at,label,small)
box(25,20,340,180,'Веб-интерфейс',['Jinja2, HTML, CSS, JS','Каталог, кабинет, әкімші'])
box(835,20,340,180,'REST API v1',['JSON, HTTP мәртебелері','requests / Locust клиенті'])
box(430,285,340,195,'Flask және сервистер',['Account / Stock / Booking','Wallet / Query','Рөлдер, ережелер, DTO'])
box(25,550,340,195,'Аутентификация',['Сессия cookie, uid','Құпиясөз хэші','player / admin / boss'])
box(835,550,340,195,'Қауіпсіздік',['CSRF, валидация, RBAC','Параметрлі SQL, escaping','Құпиясыз оқиға журналы'])
box(430,620,340,195,'SQLiteRepository',['7 кесте, FK, CHECK','BEGIN / SAVEPOINT','WAL, файлда сақтау'])
arrow([(195,200),(195,260),(490,260),(490,285)],'HTML / форма',(230,218))
arrow([(1005,200),(1005,260),(710,260),(710,285)],'JSON / HTTP',(800,218))
arrow([(430,400),(195,400),(195,550)],'Сессияны тексеру',(215,430))
arrow([(770,400),(1005,400),(1005,550)],'Сұранысты қорғау',(790,430))
arrow([(600,480),(600,620)],'SQL / транзакция',(615,535))
im.save(OUT/'architecture.png',dpi=(300,300))

load=json.loads((ROOT/'docs/lab8/load/summary.json').read_text())
assert len(load)==4  # Nonzero exit is genuine evidence when requests failed.
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11})
users=[str(x['users']) for x in load]
fig,axes=plt.subplots(2,2,figsize=(11,7.5),layout='constrained')
specs=[('avg_ms','Орташа жауап, мс','#235789'),('rps','Өткізу қабілеті, сұраныс/с','#16806a'),
       ('cpu_mean_percent','Сервер CPU, орташа %','#7b4e9b'),('ram_peak_mib','Сервер RAM, peak RSS MiB','#ac6831')]
for ax,(key,title,color) in zip(axes.flat,specs):
    vals=[x[key] for x in load];bars=ax.bar(users,vals,color=color,width=.55)
    ax.set_title(title,loc='left');ax.set_xlabel('Виртуалды пайдаланушылар')
    ax.set_ylim(0,max(vals)*1.3 if max(vals) else 1);ax.spines[['top','right']].set_visible(False)
    ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
    ax.bar_label(bars,fmt='%.1f',padding=3)
fig.savefig(OUT/'load-comparison.png',dpi=180)
plt.close(fig)
fig,ax=plt.subplots(figsize=(10,4),layout='constrained')
ax.plot(users,[x['avg_ms'] for x in load],marker='o',label='Average')
ax.plot(users,[x['p95_ms'] for x in load],marker='s',label='p95')
ax.set(xlabel='Виртуалды пайдаланушылар',ylabel='Жауап уақыты, мс')
ax.legend();ax.grid(alpha=.2);ax.spines[['top','right']].set_visible(False)
fig.savefig(OUT/'response-percentile.png',dpi=180)
plt.close(fig)
print('Architecture and load figures saved.')
