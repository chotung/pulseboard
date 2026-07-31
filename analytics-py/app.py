import os
import json
from flask import Flask, jsonify, render_template_string
import redis
from collections import Counter
from datetime import datetime

app = Flask(__name__)

# Redis connection
redis_host = os.getenv('REDIS_HOST', 'localhost')
redis_port = int(os.getenv('REDIS_PORT', '6379'))
redis_client = redis.Redis(host=redis_host, port=redis_port, decode_responses=True)

# Simple HTML dashboard template
DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Pulseboard Analytics</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        h1 { color: #333; border-bottom: 3px solid #4CAF50; padding-bottom: 10px; }
        .metric { background: #f9f9f9; padding: 20px; margin: 15px 0; border-left: 4px solid #4CAF50; border-radius: 4px; }
        .metric h3 { margin-top: 0; color: #555; }
        .metric .value { font-size: 2em; font-weight: bold; color: #4CAF50; }
        .level-breakdown { display: flex; gap: 15px; flex-wrap: wrap; }
        .level-card { flex: 1; min-width: 150px; padding: 15px; background: #fff; border: 2px solid #ddd; border-radius: 4px; text-align: center; }
        .level-card.error { border-color: #f44336; color: #f44336; }
        .level-card.warn { border-color: #ff9800; color: #ff9800; }
        .level-card.info { border-color: #2196F3; color: #2196F3; }
        .level-card.debug { border-color: #9E9E9E; color: #9E9E9E; }
        .refresh { margin: 20px 0; }
        .refresh button { background: #4CAF50; color: white; border: none; padding: 10px 20px; border-radius: 4px; cursor: pointer; font-size: 16px; }
        .refresh button:hover { background: #45a049; }
    </style>
    <script>
        function refreshStats() {
            fetch('/api/stats')
                .then(res => res.json())
                .then(data => {
                    document.getElementById('total-events').textContent = data.total_events;
                    document.getElementById('error-count').textContent = data.by_level.error || 0;
                    document.getElementById('warn-count').textContent = data.by_level.warn || 0;
                    document.getElementById('info-count').textContent = data.by_level.info || 0;
                    document.getElementById('debug-count').textContent = data.by_level.debug || 0;
                });
        }
        setInterval(refreshStats, 5000); // Auto-refresh every 5 seconds
    </script>
</head>
<body>
    <div class="container">
        <h1>Pulseboard Analytics Dashboard</h1>

        <div class="refresh">
            <button onclick="refreshStats()">Refresh Now</button>
            <span style="color: #666; margin-left: 10px;">Auto-refreshes every 5 seconds</span>
        </div>

        <div class="metric">
            <h3>Total Events</h3>
            <div class="value" id="total-events">{{ stats.total_events }}</div>
        </div>

        <div class="metric">
            <h3>Events by Level</h3>
            <div class="level-breakdown">
                <div class="level-card error">
                    <h4>ERROR</h4>
                    <div class="value" id="error-count">{{ stats.by_level.get('error', 0) }}</div>
                </div>
                <div class="level-card warn">
                    <h4>WARN</h4>
                    <div class="value" id="warn-count">{{ stats.by_level.get('warn', 0) }}</div>
                </div>
                <div class="level-card info">
                    <h4>INFO</h4>
                    <div class="value" id="info-count">{{ stats.by_level.get('info', 0) }}</div>
                </div>
                <div class="level-card debug">
                    <h4>DEBUG</h4>
                    <div class="value" id="debug-count">{{ stats.by_level.get('debug', 0) }}</div>
                </div>
            </div>
        </div>
    </div>
</body>
</html>
"""

@app.route('/')
def dashboard():
    """Render the analytics dashboard"""
    stats = get_stats()
    return render_template_string(DASHBOARD_HTML, stats=stats)

@app.route('/api/stats')
def api_stats():
    """API endpoint for statistics"""
    return jsonify(get_stats())

@app.route('/api/events')
def api_events():
    """API endpoint to get recent events"""
    limit = 100
    events = redis_client.lrange('events', -limit, -1)

    parsed_events = []
    for event_str in events:
        try:
            event = json.loads(event_str)
            parsed_events.append(event)
        except json.JSONDecodeError:
            continue

    return jsonify({
        'events': parsed_events,
        'count': len(parsed_events)
    })

@app.route('/health')
def health():
    """Health check endpoint"""
    try:
        redis_client.ping()
        return jsonify({'status': 'healthy', 'redis': 'connected'}), 200
    except:
        return jsonify({'status': 'unhealthy', 'redis': 'disconnected'}), 503

def get_stats():
    """Calculate statistics from Redis events"""
    events = redis_client.lrange('events', 0, -1)

    total_events = len(events)
    level_counts = Counter()

    for event_str in events:
        try:
            event = json.loads(event_str)
            level = event.get('level', 'unknown')
            level_counts[level] += 1
        except json.JSONDecodeError:
            continue

    return {
        'total_events': total_events,
        'by_level': dict(level_counts)
    }

if __name__ == '__main__':
    port = int(os.getenv('PORT', '5000'))
    app.run(host='0.0.0.0', port=port, debug=False)
