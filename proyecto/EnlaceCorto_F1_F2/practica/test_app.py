from concurrent.futures import ThreadPoolExecutor
import pytest
from fastapi.testclient import TestClient
from app import create_app

TOKEN = 'clave-exclusiva-de-pruebas-no-productiva'
HEADERS = {'Authorization': 'Bearer ' + TOKEN}

@pytest.fixture
def client(tmp_path):
    with TestClient(create_app('sqlite:///' + str(tmp_path/'test.db'), TOKEN)) as c:
        yield c

def make(client):
    r=client.post('/api/links', json={'url':'https://www.ipn.mx/'}, headers=HEADERS)
    assert r.status_code == 201
    return r.json()['code']

def test_authorization(client):
    assert client.post('/api/links', json={'url':'https://example.org'}).status_code == 401
    assert client.get('/api/links').status_code == 401
    assert client.get('/api/metrics').status_code == 401

@pytest.mark.parametrize('url',['javascript:alert(1)','ftp://example.org','https://a b','https://user:pass@example.org','https://example.org:bad'])
def test_invalid_destinations(client,url):
    assert client.post('/api/links',json={'url':url},headers=HEADERS).status_code == 422

def test_redirect_stats_and_disable(client):
    code=make(client)
    r=client.get('/r/'+code,follow_redirects=False)
    assert r.status_code==302 and r.headers['location']=='https://www.ipn.mx/'
    assert client.get('/api/links/'+code+'/stats',headers=HEADERS).json()['total']==1
    assert client.delete('/api/links/'+code,headers=HEADERS).status_code==204
    assert client.get('/r/'+code,follow_redirects=False).status_code==404
    assert client.get('/api/links/'+code+'/stats',headers=HEADERS).json()['total']==1

def test_unknown_link(client):
    assert client.get('/r/inexistente').status_code == 404

def test_concurrent_visits_are_not_lost(client):
    code=make(client)
    with ThreadPoolExecutor(max_workers=10) as pool:
        responses=list(pool.map(lambda _: client.get('/r/'+code,follow_redirects=False),range(50)))
    assert all(r.status_code==302 for r in responses)
    assert client.get('/api/links/'+code+'/stats',headers=HEADERS).json()['total']==50

def test_persistence_after_restart(tmp_path):
    url='sqlite:///'+str(tmp_path/'persistent.db')
    with TestClient(create_app(url,TOKEN)) as c:
        code=make(c)
        c.get('/r/'+code,follow_redirects=False)
    with TestClient(create_app(url,TOKEN)) as c:
        assert c.get('/api/links/'+code+'/stats',headers=HEADERS).json()['total']==1
        assert c.get('/r/'+code,follow_redirects=False).status_code==302

def test_write_rate_limit(client):
    for _ in range(60):
        make(client)
    assert client.post('/api/links',json={'url':'https://example.org'},headers=HEADERS).status_code==429
