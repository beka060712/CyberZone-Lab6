"""Render saved, genuine measurements as clearly labelled evidence pages."""
from collections import Counter
from html import escape
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT/'docs/lab8'
OUT = BASE/'evidence'
OUT.mkdir(exist_ok=True)

def read(path):
    return json.loads((BASE/path).read_text(encoding='utf-8-sig'))

def table(headers,rows):
    return '<table><tr>'+''.join('<th>'+escape(str(x))+'</th>' for x in headers)+'</tr>'+''.join(
        '<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>' for row in rows)+'</table>'

def save(name,title,content,source):
    (OUT/(name+'.html')).write_text('''<!doctype html><html lang="kk"><meta charset="utf-8"><title>'''+title+'''</title>
    <style>*{box-sizing:border-box}body{margin:0;background:#eef1f4;color:#16283b;font:20px Arial,sans-serif}
    main{margin:24px auto;padding:30px;background:white;max-width:1160px;border:1px solid #d5dce3}
    h1{font-size:30px;margin:8px 0 20px}h2{font-size:23px}p{line-height:1.4}.label{font-size:15px;color:#53657a}
    table{width:100%;border-collapse:collapse;font-size:18px}td,th{padding:12px;border:1px solid #d5dce3;text-align:left;vertical-align:top}
    th{background:#e8eef5}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:17px Consolas,monospace;padding:18px;background:#f4f6f8}
    .ok{color:#156640}.big{font-size:28px;font-weight:bold}</style><main><div class="label">CyberZone Lab 8 — нақты нәтижелерді қарау беті</div><h1>'''+
    escape(title)+'</h1>'+content+'<p class="label">Дереккөз: '+escape(source)+
    '. Бұл бет сақталған құрал нәтижелерінен жасалды; Postman немесе терминал интерфейсі емес.</p></main></html>',encoding='utf-8')

cases=[('GET: тізім','test_api_get_200',0),('POST: қосу','test_api_post_201',1),
       ('PUT: өзгерту','test_api_put_200',1),('DELETE: жою','test_api_delete_204',2),
       ('Бос JSON','test_api_empty_400',1),('Бұзылған JSON','test_api_malformed_json_400',1),
       ('Жоқ пайдаланушы','test_api_missing_user_404',1),('Кірусіз сұраныс','test_security_unauthorized_401',0)]
rows=[]
for title,name,index in cases:
    x=read('verification/http/'+name+'.json')[index]
    body=x['response']
    if name=='test_api_get_200': body={'count':body['count'],'items':'30 жазба, толық JSON жеке файлда'}
    rows.append([title,f"{x['method']} {x['path']}",x['status'],json.dumps(body,ensure_ascii=False)])
save('api','REST API: нақты HTTP жауаптары',table(['Сценарий','Сұраныс','HTTP','Жауап'],rows),'verification/http/*.json')

db=read('verification/database.json')
save('database','SQLite: CRUD және транзакцияны кері қайтару',
     table(['Қадам','Нақты нәтиже'],[
     ['Кестелер',', '.join(db['tables'])],['Foreign keys',db['foreign_keys']],
     ['INSERT → SELECT',f"id={db['insert_read']['id']}, ram={db['insert_read']['ram']}"],
     ['UPDATE → SELECT',f"ram={db['update_read']['ram']}"],['DELETE → COUNT',db['delete_remaining']],
     ['Әдейі NOT NULL қатесі',db['expected_error']],
     ['ROLLBACK: өзгеріске дейін / кейін',f"RAM {db['rollback']['before']['ram']} / {db['rollback']['after']['ram']}; unchanged={db['rollback']['unchanged']}"],
     ['Тұтастық тексеруі',f"integrity_check={db['integrity_check']}; foreign_key_check={db['foreign_key_check']}"],
     ['Қайта ашу',db['reopen']]])+'<h2>Нақты SQL trace үзіндісі</h2><pre>'+escape('\n'.join(db['sql_trace'][-9:]))+'</pre>',
     'verification/database.json, tools/lab8/database_evidence.py')

suite=next(ET.parse(BASE/'verification/all-tests.xml').getroot().iter('testsuite'))
counts=Counter(t.get('classname','').split('.')[1] for t in suite.findall('testcase'))
coverage=ET.parse(BASE/'verification/coverage.xml').getroot()
save('tests','Автоматтандырылған тесттер',
     '<p class="big ok">'+suite.get('tests')+' тест; '+suite.get('failures')+' failed; '+suite.get('errors')+' error; '+suite.get('skipped')+' skipped</p>'+
     table(['Топ','Саны'],sorted(counts.items()))+
     '<p>Жолдар қамтылуы: '+f"{float(coverage.get('line-rate'))*100:.2f}%"+' ('+coverage.get('lines-covered')+'/'+coverage.get('lines-valid')+')</p>'+
     '<pre>'+escape('\n'.join((BASE/'verification/all-tests.txt').read_text(encoding='utf-8-sig').splitlines()[-4:]))+'</pre>',
     'verification/all-tests.xml, coverage.xml, all-tests.txt')

security=[]
test_results={re.sub(r'[^A-Za-z0-9_.-]','_',t.get('name')):
              ('FAIL' if t.find('failure') is not None or t.find('error') is not None else 'PASS')
              for t in suite.findall('testcase')}
for filename in sorted((BASE/'verification/http').glob('test_security*.json')):
    data=json.loads(filename.read_text(encoding='utf-8'))
    records=[x for x in data if x['path']!='/api/v1/auth/login' or x['status']!=200]
    security.append([filename.stem.removeprefix('test_security_'),
                     ', '.join(str(x['status']) for x in (records or data)),
                     test_results.get(filename.stem,'NOT FOUND')])
scan=read('verification/bandit.json')
save('security','Қауіпсіздік: HTTP және статикалық талдау',
     table(['Тексеру','Нақты HTTP','pytest'],security)+'<p class="big ok">Bandit: '+str(len(scan['results']))+' finding</p>'+
     '<p>Нақты test_security_sensitive_errors_and_logs тесті жауап пен events.log ішінен құпия маркер, пароль, CSRF және password_hash шықпайтынын тексереді.</p>'+
     '<p>Bandit: 6 жеке nosec белгісі. SQL идентификаторлары бекітілген модельдерден алынады; барлық енгізілетін мәндер параметрмен беріледі. B105 — валидация мәтіні; B104 — QR үшін hostname салыстыруы.</p>',
     'verification/http/test_security*.json, bandit.json, tests/lab8/test_security.py')

if (BASE/'load/summary.json').exists():
    load=read('load/summary.json')
    save('load','Locust: төрт сценарийдің нәтижелері',table(
        ['Users','Секунд','Сұраныс','Avg ms','p95 ms','Req/s','Error %','CPU %','RAM MiB'],
        [[x['users'],x['duration_s'],x['requests'],f"{x['avg_ms']:.2f}",f"{x['p95_ms']:.0f}",f"{x['rps']:.2f}",
          f"{100*x['failures']/x['requests']:.2f}",f"{x['cpu_mean_percent']:.1f}",f"{x['ram_peak_mib']:.1f}"] for x in load])+
         '<p>CPU: сервер процесі, 100% = бір логикалық ядро. RAM: peak RSS. Сервер мен жүктеме генераторы бір компьютерде.</p>'+
         '<p>Waitress, 32 thread, SQLite WAL. GET сұраныстарының үлесі 3:2:1; аралық күту 0,1–0,4 с. Өлшеу ортасы: localhost.</p>',
         'load/summary.json, users-*_stats.csv, users-*-resources.csv')
print('Evidence views created from recorded files.')
