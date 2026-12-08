import json
import re
from datetime import datetime
from threading import Thread
from pathlib import Path
import pytest
import requests
from werkzeug.serving import make_server
from cyberzone import create_app

NOW = datetime(2026,12,8,12,0)


@pytest.fixture
def sql_app(tmp_path):
    app = create_app({'TESTING':True,'DATABASE_PATH':tmp_path/'club.sqlite3',
                      'CLOCK':lambda:NOW,'LOG_DIR':tmp_path/'logs','SECRET_KEY':'lab8-test-only'})
    yield app
    app.extensions['repository'].close()


class ApiClient:
    def __init__(self, base):
        self.base = base
        self.session = requests.Session()
        self.token = self.session.get(base+'/api/v1/csrf',timeout=10).json()['csrf_token']
        self.trace = []

    def send(self, method, path, **kwargs):
        headers = kwargs.pop('headers', {'X-CSRF-Token':self.token})
        response = self.session.request(method,self.base+path,headers=headers,timeout=10,**kwargs)
        try:
            value = response.json()
        except ValueError:
            value = response.text[:200]
        if isinstance(value,dict):
            value = {k:v for k,v in value.items() if k != 'csrf_token'}
        self.trace.append({'method':method,'path':path,'status':response.status_code,'response':value})
        return response

    def login(self, role='admin'):
        response = self.send('POST','/api/v1/auth/login',json={'email':role+'@club.test','password':'CyberZone5!'})
        assert response.status_code == 200
        self.token = response.json()['csrf_token']
        return response


@pytest.fixture
def api(sql_app, request):
    server = make_server('127.0.0.1',0,sql_app,threaded=True)
    thread = Thread(target=server.serve_forever,daemon=True)
    thread.start()
    client = ApiClient(f'http://127.0.0.1:{server.server_port}')
    try:
        yield client
    finally:
        destination = request.config.getoption('--lab8-evidence')
        if destination:
            folder = Path(destination)
            folder.mkdir(parents=True,exist_ok=True)
            filename = re.sub(r'[^A-Za-z0-9_.-]','_',request.node.name)+'.json'
            (folder/filename).write_text(json.dumps(client.trace,ensure_ascii=False,indent=2),encoding='utf-8')
        client.session.close()
        server.shutdown()
        server.server_close()
        thread.join()
