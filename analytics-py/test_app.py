import pytest
import json
from app import app, redis_client

@pytest.fixture
def client():
    """Create a test client for the Flask app"""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client

@pytest.fixture(autouse=True)
def clear_redis():
    """Clear Redis before each test"""
    redis_client.delete('events')
    yield
    redis_client.delete('events')

def test_health_endpoint(client):
    """Test the health check endpoint"""
    response = client.get('/health')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'healthy'
    assert data['redis'] == 'connected'

def test_dashboard_renders(client):
    """Test that the dashboard page renders"""
    response = client.get('/')
    assert response.status_code == 200
    assert b'Pulseboard Analytics Dashboard' in response.data

def test_api_stats_empty(client):
    """Test stats API with no events"""
    response = client.get('/api/stats')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['total_events'] == 0
    assert data['by_level'] == {}

def test_api_stats_with_events(client):
    """Test stats API with some events"""
    # Add test events to Redis
    events = [
        {"timestamp": "2024-01-01T12:00:00Z", "level": "info", "message": "test 1"},
        {"timestamp": "2024-01-01T12:01:00Z", "level": "error", "message": "test 2"},
        {"timestamp": "2024-01-01T12:02:00Z", "level": "info", "message": "test 3"},
    ]

    for event in events:
        redis_client.rpush('events', json.dumps(event))

    response = client.get('/api/stats')
    assert response.status_code == 200
    data = json.loads(response.data)

    assert data['total_events'] == 3
    assert data['by_level']['info'] == 2
    assert data['by_level']['error'] == 1

def test_api_events(client):
    """Test events API endpoint"""
    # Add test events to Redis
    events = [
        {"timestamp": "2024-01-01T12:00:00Z", "level": "info", "message": "test event"},
    ]

    for event in events:
        redis_client.rpush('events', json.dumps(event))

    response = client.get('/api/events')
    assert response.status_code == 200
    data = json.loads(response.data)

    assert data['count'] == 1
    assert len(data['events']) == 1
    assert data['events'][0]['message'] == 'test event'

def test_api_events_limit(client):
    """Test that events API limits to 100 most recent"""
    # Add 150 events
    for i in range(150):
        event = {"timestamp": f"2024-01-01T12:00:{i:02d}Z", "level": "info", "message": f"event {i}"}
        redis_client.rpush('events', json.dumps(event))

    response = client.get('/api/events')
    assert response.status_code == 200
    data = json.loads(response.data)

    # Should only get last 100
    assert data['count'] == 100
    assert len(data['events']) == 100
