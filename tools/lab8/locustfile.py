"""Read-heavy club visitor workload; run only against the local lab server."""
from urllib.parse import urlparse
from locust import HttpUser, task, between, events


@events.init.add_listener
def local_only(environment,**kwargs):
    host = urlparse(environment.host or '').hostname
    if host not in ('127.0.0.1','localhost'):
        raise RuntimeError('This lab load test is restricted to localhost')


class ClubVisitor(HttpUser):
    wait_time = between(0.1,0.4)

    @task(3)
    def catalog_api(self):
        with self.client.get('/api/v1/computers',name='GET API computers',catch_response=True) as response:
            if response.status_code == 200 and response.json().get('count') != 30:
                response.failure('Unexpected catalog size')

    @task(2)
    def homepage(self):
        self.client.get('/',name='GET homepage')

    @task(1)
    def computer_detail(self):
        self.client.get('/computers/19',name='GET computer detail')
