"""Kazakh Lab 8 report, using genuine saved measurements and screenshots."""
import json
from PIL import Image
from report_style import *

BASE=ROOT/'docs/lab8'
load=json.loads((BASE/'load/summary.json').read_text())
env=json.loads((BASE/'load/environment.json').read_text())
ci=json.loads((BASE/'verification/ci-runs.json').read_text(encoding='utf-8-sig'))
coverage=ET.parse(BASE/'verification/coverage.xml').getroot()
assert len(load)==4 and {r['label']:r['conclusion'] for r in ci}=={'main':'success','failed':'failure','fixed':'success'}
fig=0
def picture(path,caption,width=6.5,height=6.8):
    global fig
    with Image.open(ROOT/path) as im: w,h=im.size
    fig+=1
    pic(path,f'{fig}-сурет. {caption}',min(width,height*w/h))
def h2(text):d.add_heading(text,2)
def code(text):
    par=p(text);par.paragraph_format.line_spacing=1.0
    for r in par.runs:r.font.size=Pt(10)

p('№8 ЗЕРТХАНАЛЫҚ ЖҰМЫС','Title')
p('CyberZone ақпараттық жүйесі','Subtitle')
p('Тақырыбы: ақпараттық жүйені кешенді интеграциялық, жүктемелік және қауіпсіздік тестілеуі. Бағдарламалық жобаның сапасын бақылауды автоматтандыру.')
p('Пәні: Ақпараттық жүйелердің қолданбалы бағдарламалық жасақтамасы')
p('Орындаған: Садирбай Нұрдәулет Махсатұлы')
p('Орындау күні: 8 желтоқсан 2026 жыл')
link(p('GitHub репозиторийі: '),URL,URL)
p('Жоба ашық репозиторийде жарияланды. Есепте нақты сынақ нәтижелері, UML диаграммасы, SQLite базасының жасалуы және барлық кезеңдердің скриншоттары берілген.')
table(['Нәтиже','Көрсеткіш'],[['Автоматты тесттер','113 passed, 0 failed, 0 skipped'],
 ['№8 жаңа тесттері','33: API — 14, дерекқор — 7, қауіпсіздік — 12'],
 ['Жолдар қамтылуы',f"{float(coverage.get('line-rate'))*100:.2f}%"],
 ['Жүктеме','5, 20, 50, 100 пайдаланушы; 1, 2, 3, 3 минут'],
 ['CI','Негізгі нұсқа сәтті; әдейі қате мен түзету бөлек тармақта']],[2.1,4.4])

page('2. Жұмыстың мақсаты')
p('CyberZone компьютер клубының компоненттері бірге дұрыс жұмыс істейтінін тексеру, тұрақты SQL сақтау мен REST API қосу, жүктеме және қауіпсіздік көрсеткіштерін өлшеу, GitHub Actions арқылы код сапасын автоматты бақылау.')
p('Берілген CyberZone-Lab6 жобасы бастапқы материал ретінде қолданылды. Репозиторий атауы сақталды; осы есеп №8 тапсырмаларына сәйкес жалғастыру нұсқасын сипаттайды. Жеке №7 репозиторийі берілген жоқ.')
table(['Міндет','Орындалған жұмыс'],[['Архитектура','6 компонент, дерек алмасу, әр компонентке 2 қате жағдайы'],
 ['REST API','CRUD, қате JSON, жоқ ID, авторизациясыз сұраныстар'],['Дерекқор','7 кесте, CRUD, NOT NULL қатесі, ROLLBACK, қайта ашу'],
 ['Жүктеме','Locust CSV және HTML; секундтық CPU/RAM өлшемдері'],['Қауіпсіздік','Пароль, рөл, CSRF, SQL, XSS, журнал және Bandit'],
 ['Автоматтандыру','pytest, coverage және CI артефактілері']],[1.6,4.9])
h2('Есеп құрылымы және дәлелдердің шығу тегі')
p('Негізгі бөлімдер: архитектура (3), құралдар (4), API (5), дерекқор (6), жүктеме (7), қауіпсіздік (8), автоматты тесттер (9), CI/CD (10), қателер мен түзетулер (11), қорытынды (12). А қосымшасында барлық 22 регрессиялық интерфейс скриншоты бар.')
p('HTTP, SQL және тест нәтижелері арнайы қарау бетіне шығарылып, браузерден түсірілді. Суреттер нақты JSON, XML және журналдарға сүйенеді; Postman немесе терминал терезесі ретінде көрсетілмейді. GitHub Actions суреттері тікелей GitHub бетінен алынды.')
source('№8 дәлелдер бумасы','docs/lab8')

page('3. Ақпараттық жүйенің архитектурасы')
p('Браузер HTML формаларын Flask маршрутына жібереді. REST клиенті /api/v1 арқылы JSON алмасады. Екі интерфейс ортақ бизнес-сервистерді пайдаланады, ал SQLiteRepository өзгерістерді SQL транзакциясында сақтайды.')
picture('docs/lab8/figures/architecture.png','Компоненттер және дерек алмасу бағыттары',height=5.2)
p('Сессиядағы uid пайдаланушыны анықтайды. Сервистер рөл мен бизнес-ережелерді, CSRF фильтрі өзгерту сұраныстарын тексереді. Операция нәтижесі құпия мәндерсіз аудит журналына жазылады.')
source('Қолданбаны құрастыру','cyberzone/__init__.py')

page('3.1. Компоненттердің қате жағдайлары')
table(['Компонент','Қате 1','Қате 2','Интеграция'],[
 ['UI','Форма мәні жарамсыз','CSRF ескірген','UI → Flask → сервис'],['Сервер','Бронь уақыты қабаттасады','Төлем жартылай жазылады','Booking → Wallet → SQL'],
 ['Дерекқор','NOT NULL/FK бұзылады','Қайта ашуда дерек жоғалады','Rollback және reopen'],['Auth','Пароль қате','Ойыншы әкімші әрекетін жасайды','Сессия → user → рөл'],
 ['REST API','JSON бос не бұзылған','Жоқ ID сұралады','HTTP → validator → SQL'],['Қауіпсіздік','CSRF токені жоқ','Жауап/журнал құпияны ашады','Фильтр → handler → audit']],[1,1.7,1.8,2])
p('Бронь қатесі кезінде HTTP жауабы ғана емес, баланс, бронь және төлем санының өзгермегені салыстырылады. Бұл тексеру бірнеше компоненттің байланысын қамтиды.')
picture('docs/lab8/screens/sqlite-home.png','SQLite нұсқасындағы басты бет',height=3.5)

page('3.2. UML класс диаграммасы')
picture('docs/diagrams/08-uml-classes-report.png','Негізгі алты домен класы және байланыстары',width=6.3,height=6.6)
p('Сызба негізгі атрибуттарды көрсетеді. Zone компьютерлер мен тарифтерді біріктіреді; Booking пайдаланушыны, компьютерді және тарифті байланыстырады. Payment әмиян қозғалысын сақтайды. Бір броньға ең көбі бір төлем жазылады. receipts техникалық кестесі қайталама толықтыруды тоқтатады: User 1 → receipts 0..*.')
source('Толық модельдер','cyberzone/models.py')

page('4. Қолданылған бағдарламалық құралдар')
table(['Құрал','Нұсқа / қызметі'],[['Python','Жергілікті 3.14.7; CI: Ubuntu, Python 3.11.18'],['Flask / SQLite','3.1.3 / 3.50.4, сервер және тұрақты сақтау'],
 ['requests / pytest','2.34.2 / 9.2.0, нақты HTTP және автоматты тесттер'],['Playwright','1.64.1, браузер тесттері және скриншоттар'],
 ['Locust / psutil','2.48.0 / 7.2.2, жүктеме және CPU/RAM'],['Waitress','3.0.2, 32 ағынды жергілікті сервер'],
 ['Bandit / pytest-cov','1.9.4 / 7.1.0, талдау және қамту'],['GitHub Actions','push/PR тексеруі және артефактілер']],[1.8,4.7])
h2('Орнату және іске қосу')
code('python -m venv .venv\n.\\.venv\\Scripts\\python.exe -m pip install -r requirements-lab8.txt\n.\\.venv\\Scripts\\python.exe -m playwright install chromium\n.\\.venv\\Scripts\\python.exe run.py')
p('Мекенжай: http://127.0.0.1:5066/. Алғашқы іске қосу instance/cyberzone.sqlite3 файлын жасайды. Тесттер уақытша базаға, жүктеме instance/lab8-load.sqlite3 файлына жазылады.')
p('Демо рөлдер: player@club.test, admin@club.test, boss@club.test. Оқу паролі: CyberZone5!. Бұлар нақты адамдардың жазбалары емес.')
source('Бекітілген тәуелділіктер','requirements-lab8.txt')

page('5. REST API интеграциялық тестілеуі')
p('requests.Session нақты HTTP серверіне сұраныс жібереді. Алдымен GET /api/v1/csrf орындалады; өзгерту сұранысына X-CSRF-Token қосылады. Кіргеннен кейін жаңартылған токен пайдаланылады. Әр тест таза SQLite базасынан басталады.')
table(['Операция','Күтілген / нақты','Жауап және қорытынды'],[
 ['GET /computers','200 / 200','count=30; каталог оқылды'],['POST /computers','201 / 201','id=31, LAB8-PC, RAM=32; SQL-де бар'],
 ['PUT /computers/19','200 / 200','RAM=64; кейінгі GET өзгерісті көрсетті'],['DELETE /computers/31','204 / 204','Бос жауап; кейінгі GET — 404'],
 ['POST бос {}','400 / 400','error=json; JSON объектісі бос болмауы керек'],['POST бұзылған JSON','400 / 400','error=json; JSON пішімі жарамсыз'],
 ['GET /users/99999','404 / 404','error=not_found; жазба табылмады'],['DELETE кірусіз','401 / 401','Аутентификация талап етілді']],[1.65,1.35,3.5])
p('Жолдардың алдында /api/v1 префиксі бар. RAM шекаралары: 4 және 256 қабылданды (201), 3, 257 және true қайтарылды (400). Броньды қайталау екінші төлем тудырмады. Бір receipt арқылы қайталанған толықтыру балансты қайта арттырмады.')
source('Нақты HTTP жауаптары','docs/lab8/verification/http')
source('14 API тесті','tests/lab8/test_api.py')
page('5.1. API жауаптарының скриншоты')
picture('docs/lab8/screens/evidence-api.png','requests арқылы алынған жауаптарды қарау беті',height=7.7)
p('Толық JSON файлдары репозиторийде. Құпиясөз бен CSRF токені дәлелге шығарылмайды. GET тізімі суретте ықшамдалған; бастапқы JSON-да 30 жазба бар.')

page('6. Деректер қорының құрылымы және жасалуы')
table(['Кесте','Негізгі өрістер','Байланыс / шектеу'],[
 ['zones','name, description','name — PK'],['users','id, email, password_hash, role, zone','email UNIQUE; zone → zones'],
 ['computers','id, name, zone, ram, ready','AUTOINCREMENT; name UNIQUE; RAM 4–256'],['tariffs','id, zone, minutes, price','zone → zones; minutes, price > 0'],
 ['bookings','user_id, pc_id, tariff_id, start, end, cost, state','3 FK; end > start; cost > 0'],['payments','user_id, amount, at, booking_id','booking_id UNIQUE; amount ≠ 0'],
 ['receipts','user_id, receipt','Құрама PK; receipt ұзындығы 32']],[1,2.55,2.95])
h2('6.1. Базаны жасау қадамдары')
for text in ['create_app() DATABASE_PATH параметрін немесе instance/cyberzone.sqlite3 файлын таңдайды.',
 'sqlite3.connect() байланыс ашады. PRAGMA foreign_keys=ON және journal_mode=WAL қосылады.',
 'Жаңа файлда cyberzone/schema.sql орындалады: жеті кесте мен екі индекс жасалады.',
 'Демо деректер zones → users → computers → tariffs → bookings → payments ретімен транзакцияда енгізіледі; user_version=1 қойылады.',
 'Келесі іске қосуда сақталған деректер оқылады. Өзгерістер бастапқы seed деректерімен алмастырылмайды.']:p(text,'List Number')
p('Ақша бүтін теңгемен, уақыт YYYY-MM-DDTHH:MM:SS форматында UTC+5 бойынша сақталады. Бронь қабаттасуы мен жеткілікті баланс сервис деңгейінде тексеріледі.')
source('Нақты қолданба SQL схемасы','cyberzone/schema.sql')

page('6.2. CRUD, транзакция және тұтастық')
p('Жеке уақытша базаға LAB8-SQL-PC (id=31, RAM=32) қосылды; оқу сол мәндерді қайтарды. UPDATE RAM=64 сақтады. DELETE кейін COUNT=0 болды. Базаны қайта ашқанда бастапқы 30 компьютер сақталды.')
p('Екінші транзакцияда id=19 RAM мәні 128-ге өзгертіліп, атаусыз компьютер енгізілді. NOT NULL constraint failed: computers.name қатесі шықты. ROLLBACK алдыңғы өзгерісті де жойды: RAM 32 қалпында қалды; integrity_check=ok, foreign_key_check=[].')
picture('docs/lab8/screens/evidence-database.png','Нақты CRUD және ROLLBACK дәлелі',height=5.8)
source('SQL trace және салыстырылған мәндер','docs/lab8/verification/database.json')

page('6.3. Сервис пен SQL транзакциясының байланысы')
p('SQLiteRepository.atomic() сыртқы операцияда BEGIN IMMEDIATE, кірістірілген операцияда SAVEPOINT қолданады. BookingService → WalletService шақыруы бронь мен төлемді бірге сақтайды. Сервис қателессе, екі өзгеріс те қайтарылады.')
table(['Тексеру','Қорытынды'],[['Жоқ пайдаланушыға төлем','FOREIGN KEY қатесі, өзгеріс сақталмады'],
 ['Төлемнен кейін әдейі ақау','Баланс, бронь және төлем саны бастапқыдай қалды'],['Қайта ашу','RAM=128 сақталды; seed қайталанбады'],
 ['Тарифті өзгерту','Жаңа баға 1700; бұрынғы бронь құны 1500 қалды'],['Жойылған ID','31 жойылған соң келесі ID — 32']],[2.2,4.3])
code('with repo.atomic():\n    repo.pcs.update(19, updated_pc)\n    repo.db.execute(\n        "INSERT INTO computers(zone,ram) VALUES (?,?)",\n        ("VIP", 32)\n    )\n# Атау жоқ → IntegrityError → транзакция ROLLBACK')
p('Сыртқы мәндер SQL жолына жапсырылмайды: ? параметрлері қолданылады. Кесте/баған атаулары бекітілген модельдерден алынады. Репозиторий бір сервер процесіне арналған RLock құлпын пайдаланады.')
source('SQLite адаптері','cyberzone/sqlite_repository.py')
source('7 дерекқор тесті','tests/lab8/test_database.py')

page('7. Жүктемелік тестілеу нәтижелері')
p('Locust сценарийлері кезекпен орындалды: 5 пайдаланушы — 60 с; 20 — 120 с; 50 — 180 с; 100 — 180 с. Пайдаланушылар шамамен бір секундта қосылады; бұл кезең жалпы ұзақтыққа кіреді. Әр әрекет арасындағы күту 0,1–0,4 с.')
p('GET қоспасы: /api/v1/computers — 3 бөлік, / — 2 бөлік, /api/v1/computers/19 — 1 бөлік. Бұл оқу жүктемесі; бір мезгілдегі төлем және жазу бәсекесі бөлек өлшенген жоқ.')
table(['Users','Уақыт, с','Requests','Avg, мс','p95, мс','Req/s','Error, %'],[
 [x['users'],x['duration_s'],x['requests'],f"{x['avg_ms']:.2f}",f"{x['p95_ms']:.0f}",f"{x['rps']:.2f}",f"{100*x['failures']/x['requests']:.3f}"] for x in load],[.55,.7,.95,1.0,.85,.95,1.5])
p('Error Rate = сәтсіз сұраныстар / барлық сұраныстар × 100%. p95 — сұраныстардың 95%-ы аяқталатын уақыт шегі. Throughput — секундтағы сұраныстар саны.')
table(['Users','CPU орташа, %','CPU максимум, %','RAM peak, MiB'],[
 [x['users'],f"{x['cpu_mean_percent']:.1f}",f"{x['cpu_max_percent']:.1f}",f"{x['ram_peak_mib']:.1f}"] for x in load],[.7,1.9,2.0,1.9])
p(f"Орта: {env['platform']}; {env['logical_cpus']} логикалық CPU; RAM {env['total_ram_gib']} GiB. Waitress 3.0.2, 32 ағын және SQLite WAL.")
p('CPU 100% — бір логикалық ядро; RAM — сервер процесс ағашының RSS қосындысы. Locust өлшемге кірмейді. Сервер мен генератор бір компьютерде орналасқан; нәтижелер осы оқу ортасына қатысты.')
source('Locust және ресурс өлшемдері','docs/lab8/load')

page('7.1. Жүктеме графиктері')
picture('docs/lab8/figures/load-comparison.png','Жауап, өткізу қабілеті, CPU және RAM',height=4.65)
picture('docs/lab8/figures/response-percentile.png','Орташа және p95 жауап уақыты',height=2.7)

page('7.2. 50 және 100 пайдаланушыны салыстыру')
a,b=load[2:]
p(f"50-ден 100 пайдаланушыға өткенде орташа жауап {a['avg_ms']:.2f} → {b['avg_ms']:.2f} мс ({b['avg_ms']/a['avg_ms']:.2f} есе), p95 {a['p95_ms']:.0f} → {b['p95_ms']:.0f} мс болды. Өткізу қабілеті: {a['rps']:.2f} → {b['rps']:.2f} сұраныс/с.")
p(f"Сәтсіз сұраныстар: {a['failures']} → {b['failures']}. CPU орташа {a['cpu_mean_percent']:.1f}% → {b['cpu_mean_percent']:.1f}%; RAM peak {a['ram_peak_mib']:.1f} → {b['ram_peak_mib']:.1f} MiB. Әртүрлі бірліктегі CPU мен RAM абсолют мәнімен өзара салыстырылмайды.")
p('50 пайдаланушыда Windows ConnectionAbortedError 10053 тіркелді. Бірнеше сұраныстың ұзақ кідіруі орташа уақытты p95-тен жоғарылатты. Waitress журналы кезектің өскенін көрсетті. Қосылымның үзілу себебі толық оқшауланған жоқ; localhost пен генератордың бір машинада болуы нәтижеге әсер етуі мүмкін.')
p('Алдымен профайлинг және бөлек генераторда қайталау ұсынылады. Ықтимал шектеу — әр сұранысты қамтитын RLock және қайта оқылатын каталог. Кэш, SQL сүзгісі, индекстер және қажет болса PostgreSQL/бөлек қосылымдар өлшеумен тексерілуі керек.')
picture('docs/lab8/screens/evidence-load.png','Locust CSV және psutil өлшемдерін қарау беті',height=3.25)
link(p('Әдістеме: '),'Locust headless','https://docs.locust.io/en/stable/running-without-web-ui.html')

page('8. Қауіпсіздік тестілеу нәтижелері')
table(['Сценарий','Күтілген / нақты','Қорытынды'],[['Бос пароль','400 / 400','Тіркелу қабылданбады'],
 ['Тек сан / тек әріп','400 / 400','Әріп пен сан талабы іске асты'],['Қате логин','401 / 401','Кіру болмады'],
 ['Кірусіз DELETE','401 / 401','Қорғалған ресурс жабық'],['Ойыншының әкімші DELETE-і','403 / 403','Рөл шектеуі сақталды'],
 ['Қате JSON','400 / 400','Формат тексерілді'],['Басқаның профилі / броні','403 / 403','Өзге дерек берілмеді'],
 ['CSRF жоқ PUT/DELETE','400 / 400','Өзгертуге жол берілмеді'],['SQL injection жолы','201 / 201','Мәтін ретінде сақталды; users бар'],
 ['HTML payload','200 / 200','HTML escape жасалды'],['Ішкі сервис қатесі','503 / 503','Жауап/журналда құпия мән жоқ']],[2.1,1.2,3.2])
p('Құпия туралы тест жауап пен events.log мәтінін бірге тексереді: PRIVATE_DATABASE_MARKER, пароль, CSRF және password_hash кездеспеуі керек. HttpOnly cookie, nosniff және DENY тақырыптары да тексерілді.')
p('Bandit 1.9.4: ашық finding саны — 0. Алты жеке ескерту түсіндірмемен шектелді: төрт SQL құрастыру орны бекітілген идентификатор қолданады; B105 — пароль туралы валидация мәтіні; B104 — QR үшін hostname салыстыруы. Бұл толық қауіпсіздік кепілдігі емес.')
p('Шектеулер: rate limiting және production HTTPS баптауы қосылмаған. Пароль талабы минималды. Желіге жариялар алдында демо жазбаларды алып тастап, тұрақты құпия кілт пен Secure cookie баптау қажет.')
source('12 қауіпсіздік тесті','tests/lab8/test_security.py')

page('8.1. Қауіпсіздік дәлелдерінің скриншоты')
picture('docs/lab8/screens/evidence-security.png','Қауіпсіздік сценарийлері және Bandit нәтижесі',height=7.7)
link(p('Құрал құжаттамасы: '),'Bandit','https://bandit.readthedocs.io/en/latest/start.html')

page('9. Автоматты тестілеу нәтижелері')
p(f"113 тест өтті, 0 қате, 0 өткізіп жіберу; ұзақтығы 74,09 с. Жолдар қамтылуы {coverage.get('lines-covered')}/{coverage.get('lines-valid')} = {float(coverage.get('line-rate'))*100:.2f}%. Бұл branch coverage емес.")
table(['Топ','Саны','Не тексереді'],[['Бұрынғы unit/integration/regression','80','Бизнес-логика, маршруттар, браузер'],
 ['№8 API','14','CRUD, JSON, ID, RAM шекаралары, қайталау'],['№8 SQLite','7','Rollback, FK, reopen, тариф, ID'],
 ['№8 қауіпсіздік','12','Пароль, рөл, CSRF, SQL, XSS, журнал']],[2.2,.7,3.6])
picture('docs/lab8/screens/evidence-tests.png','JUnit, coverage және pytest журналы',height=5.4)
source('Толық JUnit нәтижесі','docs/lab8/verification/all-tests.xml')

page('10. GitHub Actions және CI/CD')
p('test.yml push, pull_request және workflow_dispatch оқиғаларында іске қосылады. Ubuntu runner Python 3.11, тәуелділіктер мен Chromium орнатады; pytest және Bandit орындайды; бастапқы код ZIP архивін және дәлелдерді сақтайды.')
p('Тест сәтсіз болса, жинақтау орындалмайды. Нәтижені жүктеу always() арқылы орындалады. Бұл жұмыста CI және жиналған артефакт бар; production deploy бапталмаған.')
bad=next(r for r in ci if r['label']=='failed');fixed=next(r for r in ci if r['label']=='fixed');main=next(r for r in ci if r['label']=='main')
p('codex/lab8-ci-demo тармағында әдейі assert 1500 * 2 == 2500 қатесі енгізілді. Нәтиже — 1 failed, 113 passed. Бұл қате main тармағына қосылған жоқ.')
picture('docs/lab8/screens/github-failed.png','GitHub Actions әдейі қате тестті анықтады',height=4.8)
link(p('Сәтсіз іске қосу: '),str(bad['id']),bad['html_url'])
source('Workflow конфигурациясы','.github/workflows/test.yml')

page('10.1. Түзетуден кейінгі CI нәтижесі')
p('Күтілетін мән 3000-ға түзетіліп, жаңа commit жіберілді. Actions автоматты қайта іске қосылды: 114 тест өтті. Қосымша бір тест — CI демонстрациясы; main нұсқасында 113 тест бар.')
picture('docs/lab8/screens/github-fixed.png','Түзетілген тармақтың сәтті тексеруі',height=4.3)
for label,r in [('Түзетілген іске қосу',fixed),('Негізгі нұсқа',main)]:link(p(label+': '),str(r['id']),r['html_url'])
table(['Нұсқа','Commit','Қорытынды'],[['main',main['head_sha'][:7],'113 passed; success'],
 ['Әдейі қате',bad['head_sha'][:7],'1 failed, 113 passed'],['Түзетілген',fixed['head_sha'][:7],'114 passed; success']],[2.25,1,3.25])
p('lab8-quality-evidence артефактісінде pytest.xml, coverage.xml, HTTP JSON, bandit.json және сәтті жинақта CyberZone-Lab8.zip бар. Есептен кейінгі құжаттама commit-тері де workflow арқылы тексеріледі.')
link(p('Нұсқаулық: '),'GitHub Python CI','https://docs.github.com/en/actions/tutorials/build-and-test-code/python')

page('11. Қателер және оларды түзету жолдары')
table(['Кемшілік','Жасалған өзгеріс','Тексеру'],[['Тек жадта сақтау','SQLiteRepository, 7 кесте','CRUD, FK, rollback, reopen'],
 ['Нұсқаланған REST API жоқ','/api/v1 маршруттары','14 API тесті және HTTP іздері'],
 ['Әлсіз 8 таңбалы пароль','Әріп пен сан талабы','Бос, сандық, әріптік пароль: 400'],
 ['API өзгерту әдістерін қорғау','CSRF және рөл тексеруі','401, 403, CSRF жоқ 400'],
 ['pytest опциясы кеш тіркелді','Опция түбірлік conftest-ке көшті','113 passed'],
 ['Windows launcher өлшенді','Сервердің процесс ағашы өлшенді','Төрт сценарий қайта орындалды'],
 ['Жүктемеде 10053 қатесі','Қосылым үзілуі тіркелді; түпкі себеп оқшауланған жоқ','Бөлек генератор мен профайлинг ұсынылады'],
 ['CI-дегі әдейі қате','2500 орнына 3000 қойылды','Жеке тармақ failure → success']],[1.8,2.45,2.25])
p('Алғашқы жүктеме байқауындағы CPU=0 және RAM≈4 MiB Python іске қосқышының көрсеткіші болды. Ол қорытынды кестеге кірмейді. Есептегі төрт сценарий түзетілген өлшеу скриптімен алынған.')
p('Bandit ережелері жаппай өшірілген жоқ: тек қаралған алты жолда ереже мен себеп көрсетілген. Жүктеме кезінде табылған мәселе түзетілді деп көрсетілмейді; оны оқшаулау келесі тәжірибені қажет етеді.')

page('12. Қорытынды')
p('CyberZone-да интерфейс, сервер, аутентификация, REST API және тұрақты SQLite сақтау қабаты біріктірілді. Сұраныстар нақты HTTP арқылы тексерілді; SQL қатесі транзакцияны кері қайтарды және деректер тұтастығы сақталды.')
p(f"113 автоматты тест өтті, жолдар қамтылуы {float(coverage.get('line-rate'))*100:.2f}%. Қауіпсіздік сценарийлері пароль, рөл, CSRF, SQL параметрлері, HTML escaping және құпия мәндердің жауап/журналға шықпауын тексерді. Bandit ашық finding көрсеткен жоқ.")
p(f"Төрт Locust сценарийінде {sum(x['requests'] for x in load):,} сұраныстың {sum(x['failures'] for x in load)}-і сәтсіз аяқталды. 50 және 100 пайдаланушы жауап, throughput, CPU және RAM бойынша салыстырылды. Қосылым үзілуі мен кезектің өсуі тіркелді.")
p('Actions негізгі нұсқаны сәтті тексерді. Жеке тармақтағы қате тест pipeline-ды тоқтатты; түзетілген commit қайта сәтті өтті. Код өзгерісінен кейін сапаны автоматты бақылау нақты көрсетілді.')
p('Нәтижелердің шегі: localhost-та оқу сұраныстары тексерілді. Сыртқы желі, production дерек көлемі және көппроцесті SQL жазу бәсекесі өлшенген жоқ. Келесі кезең — жазу жүктемесі, бөлек генератор, профайлинг және production конфигурациясы.')
link(p('Жоба және барлық дәлелдер: '),URL,URL)
h2('Дереккөздер')
for label,url in [('SQLite транзакциялары','https://www.sqlite.org/lang_transaction.html'),('SQLite сыртқы кілттері','https://www.sqlite.org/foreignkeys.html'),('Python sqlite3','https://docs.python.org/3/library/sqlite3.html')]:link(p(),label,url)

page('12.1. Бақылау сұрақтарына жауаптар')
answers=[('Интеграциялық тест мақсаты','Компоненттер бірге дұрыс жұмыс істейтінін және дерек алмасуды тексеру.'),
 ('Unit және Integration','Unit жеке ережені оқшау тексереді; Integration HTTP, сервис және сақтау байланысын қамтиды.'),
 ('HTTP мәртебелері','200 — сәтті; 201 — жасалды; 204 — денесіз сәтті; 400 — қате енгізу; 401 — кіру қажет; 403 — рұқсат жоқ; 404 — табылмады.'),
 ('Жүктеме түрлері','Load — қалыпты, stress — шектен асыру, spike — күрт өсу, soak — ұзақ сынау.'),
 ('Response Time және Throughput','Бір сұраныстың аяқталу уақыты және бір секундтағы сұраныстар саны.'),
 ('Транзакция тұтастығы','BEGIN/COMMIT/ROLLBACK, SAVEPOINT, FK, UNIQUE және CHECK арқылы.'),
 ('Қауіпсіздік мақсаты','Рұқсатсыз әрекет, енгізу арқылы шабуыл және құпияның таралуын анықтау.'),
 ('pytest міндеті','Сценарийлерді қайталап орындау, қателерді жинау, fixture арқылы оқшау орта жасау.'),
 ('CI/CD әсері','Әр өзгерісті бірдей ортамен тексеріп, сәтсіз нұсқаның келесі кезеңге өтуін тоқтатады.'),
 ('Автоматты тест шегі','Тек жазылған сценарийлер тексеріледі; қамту көрсеткіші ақау жоқ екенін дәлелдемейді.'),
 ('Жүктемеге төзбесе','Профайлинг, кэш, индекс, SQL оңтайландыру; қажет болса бөлек DB мен worker.'),
 ('Құжаттау маңызы','Тәжірибені қайталауға, нұсқаларды салыстыруға және қорытындыны дәлелмен тексеруге мүмкіндік береді.')]
for i,(q,a) in enumerate(answers,1):
    par=p();par.add_run(f'{i}. {q}. ').bold=True;par.add_run(a)

labels={'01-home':'Басты бет','02-catalog':'Каталог','03-account':'Ойыншы кабинеті','04-new':'Жаңа жазба формасы','05-error':'Валидация қатесі','06-detail':'Компьютер мәліметі','07-dialog':'Әрекет диалогы','08-search':'Іздеу',
 '09-book-desktop':'Десктоптағы броньдау','09-book-phone':'Телефондағы броньдау','09-book-tablet':'Планшеттегі броньдау','10-success':'Сәтті броньдау','11-dashboard':'Басшы панелі','12-admin':'Әкімші панелі','13-settings':'Баптаулар','14-login':'Кіру','21-home-phone':'Телефондағы басты бет','22-home-zones':'Клуб аймақтары','23-floor-map':'Орындар картасы','24-floor-qr':'Орынның QR коды','25-club-booking':'Клубты броньдау','26-club-tariffs':'Тарифтер'}
shots=sorted((BASE/'screens').glob('[0-9]*.png'));assert len(shots)==22
for i in range(0,len(shots),2):
    page(f'А қосымшасы. Интерфейс ({i+1}–{i+2})')
    if i==0:p('Суреттер толық pytest кезінде браузерден алынды. Регрессиялық UI фикстурасы MemoryRepository қолданады; SQLite нұсқасы 3.1 бөлімінде және Б қосымшасында көрсетілген.')
    for shot in shots[i:i+2]:picture(str(shot.relative_to(ROOT)),labels[shot.stem],width=6.1,height=3.65 if i==0 else 3.9)
page('Б қосымшасы. SQLite интерфейсі')
picture('docs/lab8/screens/sqlite-catalog.png','SQLite базасынан оқылған каталог',width=6,height=3.8)
picture('docs/lab8/screens/sqlite-admin.png','SQLite әкімші интерфейсі',width=6,height=3.8)
d.save(OUT)
print(str(OUT));print(f'Figures: {fig}; paragraphs: {len(d.paragraphs)}')
