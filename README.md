# CyberZone — №8 зертханалық жұмыс

[GitHub репозиторийі](https://github.com/beka060712/CyberZone-Lab6)

Компьютер клубын басқару жүйесі: Flask, REST API, тұрақты SQLite сақтау, интеграциялық және қауіпсіздік тесттері, Locust және GitHub Actions. Бастапқы CyberZone-Lab6 жобасының атауы сақталды.

## Есеп және дәлелдер

Садирбай Нұрдәулет Махсатұлы, ИС-24А 2. Оқытушы: Мусайф Маржан. AIU титулдық бетімен, мазмұнымен және әр суреттің жеке GitHub сілтемесімен рәсімделген екі Word құжаты:

- [№8 зертханалық жұмыстың есебі](docs/CyberZone-Lab8-Report-Final-KK.docx) — интеграциялық, дерекқор, жүктемелік және қауіпсіздік тесттері, UML, графиктер, CI және 36 иллюстрация.
- [CyberZone жобасының қорытынды есебі](docs/CyberZone-Final-Project-Report-KK.docx) — жоба тұжырымдамасы, архитектура, SQLite базасын жасау, интерфейс, басқару, бизнес-логика, API, іске қосу және тексеру нәтижелері.
- [Барлық скриншоттар](docs/lab8/screens/), [жүктеме графиктері мен архитектура](docs/lab8/figures/), [UML диаграммасы](docs/diagrams/08-uml-classes-report.png).
- [Алдыңғы №8 есеп нұсқасы](docs/CyberZone-Lab8-Report-KK.docx).

- [№8 нәтижелері мен суреттері](docs/lab8/)
- [Нақты HTTP жауаптары](docs/lab8/verification/http/), [SQLite CRUD/rollback](docs/lab8/verification/database.json)
- [113 тесттің журналы](docs/lab8/verification/all-tests.txt), [JUnit](docs/lab8/verification/all-tests.xml), [Bandit](docs/lab8/verification/bandit.json)
- [Locust өлшемдері](docs/lab8/load/summary.json), [CSV және HTML есептері](docs/lab8/load/)
- [GitHub Actions](https://github.com/beka060712/CyberZone-Lab6/actions), [қате/түзету дәлелі](docs/lab8/verification/ci-runs.json)
- [Бұрынғы №6 есебі](docs/CyberZone-Lab6-Report-Database-UML-KK.docx) — тарихи нұсқа; онда сипатталған жадтағы сақтау №8-де SQLite-ке ауысты.

## №8 сынақтарын қайталау

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-lab8.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m pytest -q --junitxml=artifacts/pytest.xml --cov=cyberzone --lab8-evidence=artifacts/http
.\.venv\Scripts\python.exe -m bandit -r cyberzone
.\.venv\Scripts\python.exe tools/lab8/database_evidence.py
.\.venv\Scripts\python.exe tools/lab8/run_load.py
```

Locust тек `127.0.0.1:5088` оқу серверін тексереді. 5/20/50/100 пайдаланушы 60/120/180/180 секунд орындалады. CPU/RAM сервер процесс ағашынан өлшенеді; генератор бөлек есептеледі. 50 пайдаланушыда 6 Windows 10053 қосылым қатесі болды; 100 пайдаланушыда 0 қате, орташа жауап 361.94 мс. Бұл localhost нәтижесі, production өнімділігінің кепілдігі емес.

CI push және pull_request кезінде pytest, Bandit және ZIP жинақтау орындайды. Әдейі қате және түзету `codex/lab8-ci-demo` тармағында сақталған; main-да әдейі сәтсіз тест жоқ. Автоматты production deploy қосылмаған.

## REST API және дерекқор

`GET /api/v1/csrf` токен береді. Session cookie және `X-CSRF-Token` өзгерту сұраныстарына қажет; кіргеннен кейін жаңа токен алынады. `POST /api/v1/auth/login`, `/users`, `/bookings`, `/wallet/topups`; `GET /api/v1/computers`, `/computers/<id>`, `/users/<id>` және `/bookings/<id>` бар. Компьютерге POST/PUT/DELETE — әкімшіге ғана. GET=200, POST=201, PUT=200, DELETE=204; қате енгізу=400, кірусіз=401, рөл шектеуі=403, жоқ ID=404.

Алғашқы іске қосу `cyberzone/schema.sql` арқылы 7 кесте жасайды: zones, users, computers, tariffs, bookings, payments, receipts. Әдепкі файл — `instance/cyberzone.sqlite3`; `CYBERZONE_DB` арқылы ауыстырылады. Қайта ашқанда база сақталады. Жұмыс базасы Git-ке қосылмайды. `docs/database/create_demo.py` — бұрынғы жеке оқу үлгісі; нақты қолданба `cyberzone/sqlite_repository.py` пайдаланады.

## Іске қосу

Архивті шығарып, ішіндегі `CyberZone-Lab6` бумасын VS Code арқылы ашыңыз. Windows-та `Start_CyberZone.cmd` файлын екі рет басуға болады. Алғашқы орнатуға интернет қажет. Python 3.11 немесе одан жаңа нұсқамен қолмен іске қосу:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

Браузердегі мекенжай — http://127.0.0.1:5066/. Серверді тоқтату үшін Ctrl+C басыңыз.

| Рөл | Электрондық пошта | Сынақ құпиясөзі |
|---|---|---|
| Ойыншы | player@club.test | CyberZone5! |
| Екінші ойыншы | arman@club.test | CyberZone5! |
| Әкімші | admin@club.test | CyberZone5! |
| Басшы | boss@club.test | CyberZone5! |

## Архитектура мен модульдер

Flask маршруты форманы оқып, типтелген пәрмен жасайды. Сервис рөл мен ережелерді тексереді. Репозиторий өзгерісті сақтайды. Нәтижені Jinja2 көрсетеді. `create_app` репозиторий, сағат және оқиғалар қабылдағышын бір жерде байланыстырады. `REPOSITORY`, `EVENTS` және `CLOCK` параметрлерін тестте ауыстыруға болады.

| Модуль | Сервис | Операциялар |
|---|---|---|
| Клиент кабинеті | AccountService | Тіркелу, кіру, әдепкі аймақты өзгерту, клиент атын өңдеу |
| Клиент кабинеті | WalletService | Теңгерімді толықтыру, броньға төлем жазу, өз төлемдерін қарау |
| Зал және ауысым | BookingService | Бронь жасау, растау, сеансты бастау немесе аяқтау, жеке тарих |
| Зал және ауысым | StockService | Компьютер қосу, өзгерту, жою және тариф бағасын жаңарту |
| Каталог және аналитика | QueryService | Іздеу, сағаттық баға, уақыт бойынша қолжетімділік, жүктеме және түсім |

`cyberzone/business/ports.py` файлында Repository, Records, Events, Billing және бес сервистің келісімшарты анықталған. `dto.py` файлында BookRequest, ComputerInput, Slot және ClubView берілген. Ақша бүтін теңгемен, уақыт клубтың UTC+5 жергілікті уақытымен сақталады.

| Модель | Мағынасы |
|---|---|
| User | Рөл, аты, пошта, құпиясөздің хэші, әдепкі аймақ |
| Zone | Standard, VIP немесе Bootcamp аймағы |
| Computer | Аймаққа бекітілген ДК, жедел жад және жабдық күйі |
| Tariff | Аймақ, сеанс ұзақтығы және пакет бағасы |
| Booking | Ойыншы, ДК, тариф, уақыт аралығы, төленген баға және күй |
| Payment | Теңгерімге оң немесе теріс жазба, төлем болса броньға сілтеме |

## Ережелер мен сақтау

`Booking.blocks` интервалы екі жақтан қабаттасқан жазбаны табады. Бір сеанстың соңына келесісінің басы дәл келсе, орын қолжетімді. Жөндеудегі ДК, өткен уақыт, басқа аймақтың тарифі және жеткіліксіз теңгерім броньды тоқтатады. Төлем кезінде броньның бекітілген бағасы алынады. Төлем өтпесе, бронь да, баланс жазбасы да сақталмайды. Бір толықтыру формасын қайталап жібергенде ақша бір рет қана түседі. Ойыншы тек өз тарихын ашады. Жабдық пен сеансты әкімші басқарады. Басшы тек оқиды.

`SQLiteRepository` жеті кестені файлда сақтайды. `atomic()` сыртқы BEGIN IMMEDIATE және кірістірілген SAVEPOINT арқылы өзгерістерді бірге сақтайды немесе кері қайтарады. Қолданба бір сервер процесіне есептелген. Қайта іске қосқанда пайдаланушы өзгерістері сақталады. `MemoryRepository` бұрынғы оқшауланған тесттер үшін қалдырылды. Құпия деректер журналға түспейді. Операция коды, уақыт, деңгей, кезең және шақырудың бірегей нөмірі `instance/events.log` файлына жазылады. Тесттен алынған мысал — `docs/verification/events-example.log`.

## Тестілеу

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/unit
.\.venv\Scripts\python.exe -m pytest -q tests/integration
.\.venv\Scripts\python.exe -m pip install -r requirements-lab8.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m pytest -q
```

Толық жинақ: **113 тест** (80 бұрынғы және 33 жаңа №8 тесті), 0 failed, 0 skipped. Жолдар қамтылуы — **94.53%**. 24 модульдік тест Flask серверін ашпай орындалады. 10 интеграциялық тест HTTP сұрауын сервис пен репозиторийге дейін өткізеді. №5 жұмысынан қалған 46 регрессиялық тексеру де жалпы жинаққа кіреді. Толық нәтижелер `docs/verification` бумасында. Браузерлік фикстура орнатылған Chrome немесе Edge браузерін, болмаса Playwright Chromium қолданады. Скриншоттарды қайта алу үшін толық pytest командасына `--screens docs/screens` қосыңыз.

## Қорғауда көрсету

1. Ойыншымен кіріп, жеке кабинетте 500 ₸ толықтырыңыз.
2. VIP аймағынан ертеңгі 18:00 уақытына VIP-03 орнын таңдаңыз. Бір сағат 1 500 ₸ тұрады.
3. Сол аралықты қайта броньдаңыз. Қате көрінеді, екінші төлем жазылмайды.
4. Әкімшімен кіріп, броньды растаңыз. Сеанс өз уақыты келгенде басталады. Демо жинағындағы жүріп жатқан сеансты аяқтауға болады.
5. Әкімші ретінде жаңа компьютер қосып, жадын өзгертіңіз. Бронь тарихы жоқ жаңа ДК-ні жоюға болады.
6. Басшы панелінен бүгінгі және айлық түсімді салыстырыңыз. Журналдағы операция нөмірі арқылы оның басталуын және нәтижесін табыңыз.

Mermaid кодтары мен суреттер `docs/diagrams` бумасында. `.mmd` мәтінін diagrams.net қолданбасындағы Arrange → Insert → Advanced → Mermaid терезесіне қоюға болады. Қорғау сұрақтары `docs/defense.md` файлында. №8 нұсқасында SQLite адаптері Repository контрактын жүзеге асырады. Ақша мен бронь бір SQL транзакциясына кіреді. Нақты схема — `cyberzone/schema.sql`; тұрақты база — `instance/cyberzone.sqlite3`.

Standard, Bootcamp және ДК суреттерінің [дереккөзі — Pexels](https://www.pexels.com/license/). VIP интерьері №5 жобасындағы иллюстрация.

- [standard-room фотосы](https://www.pexels.com/photo/6125337/)
- [bootcamp-room фотосы](https://www.pexels.com/photo/9072216/)
- [pc-core-1 фотосы](https://www.pexels.com/photo/6489044/)
- [pc-core-2 фотосы](https://www.pexels.com/photo/5861327/)
- [pc-pro-1 фотосы](https://www.pexels.com/photo/1038916/)
- [pc-pro-2 фотосы](https://www.pexels.com/photo/7858743/)
- [pc-ultra-1 фотосы](https://www.pexels.com/photo/27559560/)
- [pc-ultra-2 фотосы](https://www.pexels.com/photo/20860011/)
