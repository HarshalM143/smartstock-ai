from fastapi.testclient import TestClient
from app.main import app

def test_health():
    with TestClient(app) as client:
        assert client.get('/health').json()['status']=='ok'


def test_kpis_and_alerts():
    with TestClient(app) as client:
        kpis = client.get('/api/kpis')
        assert kpis.status_code == 200
        assert kpis.json()['total_on_hand'] == 1300
        alerts = client.get('/api/alerts')
        assert alerts.status_code == 200
        assert any(a['type'] == 'stock_shortage' for a in alerts.json())

def test_demand_cover_assumption():
    with TestClient(app) as client:
        rows = client.get('/api/forecast').json()
        assert len(rows) >= 2
        assert all('estimated_days_of_cover' in row for row in rows)
