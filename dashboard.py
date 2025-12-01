"""
Assignment 4 - Task 2: Data Visualization Dashboard
CS7NS4 - Urban Computing Application

This module provides a web-based dashboard for visualizing:
1. Real-time noise levels
2. Historical noise trends
3. Dublin Bikes availability
4. Fused data correlations
5. Noise alerts

Uses Flask for web server and Chart.js for visualization.
"""

from flask import Flask, render_template_string, jsonify
import firebase_admin
from firebase_admin import credentials, db
from datetime import datetime, timedelta
import numpy as np
from collections import defaultdict
import threading
import time

app = Flask(__name__)

# Initialize Firebase
def init_firebase():
    try:
        firebase_admin.get_app()
    except ValueError:
        cred = credentials.Certificate('serviceAccountKey.json')
        firebase_admin.initialize_app(cred, {
            'databaseURL': 'https://urban-noise-monitoring-e705a-default-rtdb.europe-west1.firebasedatabase.app/'
        })

# HTML Template for Dashboard
DASHBOARD_HTML = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Urban Noise Monitor - Dublin</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
            min-height: 100vh;
            color: #fff;
            padding: 20px;
        }
        .header {
            text-align: center;
            margin-bottom: 30px;
        }
        .header h1 {
            font-size: 2.5em;
            background: linear-gradient(90deg, #00d4ff, #7c3aed);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 10px;
        }
        .header p {
            color: #888;
            font-size: 1.1em;
        }
        .dashboard {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 20px;
            max-width: 1400px;
            margin: 0 auto;
        }
        .card {
            background: rgba(255,255,255,0.05);
            border-radius: 16px;
            padding: 20px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255,255,255,0.1);
        }
        .card h2 {
            font-size: 1.2em;
            margin-bottom: 15px;
            color: #00d4ff;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .stat-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 15px;
        }
        .stat-box {
            background: rgba(0,212,255,0.1);
            padding: 15px;
            border-radius: 10px;
            text-align: center;
        }
        .stat-value {
            font-size: 2em;
            font-weight: bold;
            color: #00d4ff;
        }
        .stat-label {
            font-size: 0.85em;
            color: #888;
            margin-top: 5px;
        }
        .chart-container {
            position: relative;
            height: 250px;
        }
        .alert-box {
            background: rgba(255,100,100,0.2);
            border: 1px solid #ff6464;
            border-radius: 10px;
            padding: 15px;
            margin-top: 10px;
        }
        .alert-box.warning {
            background: rgba(255,200,100,0.2);
            border-color: #ffc864;
        }
        .alert-box.success {
            background: rgba(100,255,100,0.2);
            border-color: #64ff64;
        }
        .noise-level {
            font-size: 4em;
            text-align: center;
            padding: 20px;
        }
        .noise-level.quiet { color: #4ade80; }
        .noise-level.moderate { color: #facc15; }
        .noise-level.loud { color: #fb923c; }
        .noise-level.very_loud { color: #ef4444; }
        .bikes-list {
            max-height: 200px;
            overflow-y: auto;
        }
        .bike-station {
            display: flex;
            justify-content: space-between;
            padding: 10px;
            border-bottom: 1px solid rgba(255,255,255,0.1);
        }
        .refresh-btn {
            background: linear-gradient(90deg, #00d4ff, #7c3aed);
            border: none;
            padding: 10px 20px;
            border-radius: 8px;
            color: white;
            cursor: pointer;
            font-size: 1em;
            margin-top: 10px;
        }
        .refresh-btn:hover {
            opacity: 0.9;
        }
        .timestamp {
            color: #666;
            font-size: 0.8em;
            text-align: right;
            margin-top: 10px;
        }
        .full-width {
            grid-column: 1 / -1;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🎧 Urban Noise Monitor</h1>
        <p>Real-time noise analysis for Dublin City | CS7NS4 Assignment 4</p>
    </div>
    
    <div class="dashboard">
        <!-- Current Noise Level -->
        <div class="card">
            <h2>📊 Current Noise Level</h2>
            <div id="currentNoise" class="noise-level quiet">--</div>
            <div id="noiseClassification" style="text-align:center; font-size:1.2em;">Loading...</div>
            <p class="timestamp" id="noiseTimestamp">--</p>
        </div>
        
        <!-- Statistics -->
        <div class="card">
            <h2>📈 Statistics</h2>
            <div class="stat-grid">
                <div class="stat-box">
                    <div class="stat-value" id="avgNoise">--</div>
                    <div class="stat-label">Average Amplitude</div>
                </div>
                <div class="stat-box">
                    <div class="stat-value" id="maxNoise">--</div>
                    <div class="stat-label">Peak Amplitude</div>
                </div>
                <div class="stat-box">
                    <div class="stat-value" id="totalReadings">--</div>
                    <div class="stat-label">Total Readings</div>
                </div>
                <div class="stat-box">
                    <div class="stat-value" id="spikeCount">--</div>
                    <div class="stat-label">Spikes Detected</div>
                </div>
            </div>
        </div>
        
        <!-- Noise Chart -->
        <div class="card full-width">
            <h2>📉 Noise Level Over Time</h2>
            <div class="chart-container">
                <canvas id="noiseChart"></canvas>
            </div>
        </div>
        
        <!-- Dublin Bikes -->
        <div class="card">
            <h2>🚲 Dublin Bikes Near You</h2>
            <div id="bikesList" class="bikes-list">
                <p>Loading bike data...</p>
            </div>
        </div>
        
        <!-- Correlation Analysis -->
        <div class="card">
            <h2>🔗 Activity Correlation</h2>
            <div id="correlationInfo">
                <p>Analyzing relationship between urban activity and noise...</p>
            </div>
            <div class="chart-container" style="height:200px;">
                <canvas id="correlationChart"></canvas>
            </div>
        </div>
        
        <!-- Alerts -->
        <div class="card full-width">
            <h2>⚠️ Alerts & Notifications</h2>
            <div id="alertsList">
                <div class="alert-box success">✅ System running normally</div>
            </div>
            <button class="refresh-btn" onclick="refreshData()">🔄 Refresh Data</button>
        </div>
    </div>

    <script>
        let noiseChart, correlationChart;
        
        // Initialize charts
        function initCharts() {
            const ctx1 = document.getElementById('noiseChart').getContext('2d');
            noiseChart = new Chart(ctx1, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Noise Amplitude',
                        data: [],
                        borderColor: '#00d4ff',
                        backgroundColor: 'rgba(0,212,255,0.1)',
                        fill: true,
                        tension: 0.4
                    }, {
                        label: 'Moving Average',
                        data: [],
                        borderColor: '#7c3aed',
                        borderDash: [5, 5],
                        fill: false,
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: {
                            beginAtZero: true,
                            max: 1,
                            grid: { color: 'rgba(255,255,255,0.1)' },
                            ticks: { color: '#888' }
                        },
                        x: {
                            grid: { color: 'rgba(255,255,255,0.1)' },
                            ticks: { color: '#888', maxTicksLimit: 10 }
                        }
                    },
                    plugins: {
                        legend: { labels: { color: '#fff' } }
                    }
                }
            });
            
            const ctx2 = document.getElementById('correlationChart').getContext('2d');
            correlationChart = new Chart(ctx2, {
                type: 'scatter',
                data: {
                    datasets: [{
                        label: 'Bike Usage vs Noise',
                        data: [],
                        backgroundColor: '#00d4ff'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: {
                            title: { display: true, text: 'Noise Level', color: '#888' },
                            grid: { color: 'rgba(255,255,255,0.1)' },
                            ticks: { color: '#888' }
                        },
                        x: {
                            title: { display: true, text: 'Bike Usage %', color: '#888' },
                            grid: { color: 'rgba(255,255,255,0.1)' },
                            ticks: { color: '#888' }
                        }
                    },
                    plugins: {
                        legend: { labels: { color: '#fff' } }
                    }
                }
            });
        }
        
        // Classify noise level
        function classifyNoise(amplitude) {
            if (amplitude < 0.1) return { level: 'quiet', text: 'Quiet 🌙', class: 'quiet' };
            if (amplitude < 0.3) return { level: 'moderate', text: 'Moderate 🔊', class: 'moderate' };
            if (amplitude < 0.5) return { level: 'loud', text: 'Loud ⚠️', class: 'loud' };
            return { level: 'very_loud', text: 'Very Loud 🔴', class: 'very_loud' };
        }
        
        // Fetch and update data
        async function refreshData() {
            try {
                const response = await fetch('/api/data');
                const data = await response.json();
                
                // Update current noise
                if (data.current_noise) {
                    const noise = classifyNoise(data.current_noise.amplitude);
                    document.getElementById('currentNoise').textContent = 
                        (data.current_noise.amplitude * 100).toFixed(1) + '%';
                    document.getElementById('currentNoise').className = 'noise-level ' + noise.class;
                    document.getElementById('noiseClassification').textContent = noise.text;
                    document.getElementById('noiseTimestamp').textContent = 
                        'Last reading: ' + new Date(data.current_noise.timestamp).toLocaleTimeString();
                }
                
                // Update statistics
                if (data.stats) {
                    document.getElementById('avgNoise').textContent = 
                        (data.stats.mean * 100).toFixed(1) + '%';
                    document.getElementById('maxNoise').textContent = 
                        (data.stats.max * 100).toFixed(1) + '%';
                    document.getElementById('totalReadings').textContent = data.stats.count;
                    document.getElementById('spikeCount').textContent = data.stats.spikes || 0;
                }
                
                // Update noise chart
                if (data.noise_history) {
                    noiseChart.data.labels = data.noise_history.map(d => 
                        new Date(d.timestamp).toLocaleTimeString());
                    noiseChart.data.datasets[0].data = data.noise_history.map(d => d.amplitude);
                    noiseChart.data.datasets[1].data = data.moving_average || [];
                    noiseChart.update();
                }
                
                // Update bikes list
                if (data.bikes) {
                    let bikesHtml = '';
                    data.bikes.forEach(bike => {
                        bikesHtml += `
                            <div class="bike-station">
                                <span>🚲 ${bike.station_name}</span>
                                <span><strong>${bike.bikes_available}</strong> / ${bike.total_capacity}</span>
                            </div>
                        `;
                    });
                    document.getElementById('bikesList').innerHTML = bikesHtml || '<p>No bike data available</p>';
                }
                
                // Update correlation
                if (data.correlation) {
                    document.getElementById('correlationInfo').innerHTML = `
                        <p><strong>Pearson Correlation:</strong> ${data.correlation.value.toFixed(3)}</p>
                        <p>${data.correlation.interpretation}</p>
                    `;
                    
                    if (data.correlation.scatter_data) {
                        correlationChart.data.datasets[0].data = data.correlation.scatter_data;
                        correlationChart.update();
                    }
                }
                
                // Update alerts
                if (data.alerts && data.alerts.length > 0) {
                    let alertsHtml = '';
                    data.alerts.forEach(alert => {
                        const alertClass = alert.type === 'high_average_noise' ? 'warning' : '';
                        alertsHtml += `<div class="alert-box ${alertClass}">⚠️ ${alert.message}</div>`;
                    });
                    document.getElementById('alertsList').innerHTML = alertsHtml;
                } else {
                    document.getElementById('alertsList').innerHTML = 
                        '<div class="alert-box success">✅ All noise levels normal</div>';
                }
                
            } catch (error) {
                console.error('Error fetching data:', error);
            }
        }
        
        // Initialize and auto-refresh
        document.addEventListener('DOMContentLoaded', () => {
            initCharts();
            refreshData();
            setInterval(refreshData, 10000); // Refresh every 10 seconds
        });
    </script>
</body>
</html>
'''

# API Routes
@app.route('/')
def dashboard():
    return render_template_string(DASHBOARD_HTML)

@app.route('/api/data')
def get_data():
    """API endpoint returning all dashboard data"""
    init_firebase()
    
    result = {
        'current_noise': None,
        'stats': {},
        'noise_history': [],
        'moving_average': [],
        'bikes': [],
        'correlation': None,
        'alerts': []
    }
    
    try:
        # Get noise data
        noise_ref = db.reference('noise_readings')
        noise_data = noise_ref.order_by_key().limit_to_last(200).get()
        
        if noise_data:
            readings = [v for v in noise_data.values()]
            readings.sort(key=lambda x: x.get('timestamp', ''))
            
            # Current noise (latest reading)
            result['current_noise'] = readings[-1] if readings else None
            
            # Statistics
            amplitudes = [r['amplitude'] for r in readings if 'amplitude' in r]
            if amplitudes:
                result['stats'] = {
                    'mean': np.mean(amplitudes),
                    'max': max(amplitudes),
                    'min': min(amplitudes),
                    'count': len(amplitudes)
                }
                
                # Spike detection
                mean_amp = np.mean(amplitudes)
                std_amp = np.std(amplitudes)
                spikes = sum(1 for a in amplitudes if a > mean_amp + 2*std_amp)
                result['stats']['spikes'] = spikes
                
                # Alerts
                if mean_amp > 0.3:
                    result['alerts'].append({
                        'type': 'high_average_noise',
                        'message': f'Average noise ({mean_amp:.2%}) exceeds moderate threshold'
                    })
            
            # History for chart (last 100)
            result['noise_history'] = readings[-100:]
            
            # Moving average
            window = 10
            ma = []
            for i in range(len(amplitudes)):
                start = max(0, i - window//2)
                end = min(len(amplitudes), i + window//2 + 1)
                ma.append(sum(amplitudes[start:end]) / (end - start))
            result['moving_average'] = ma[-100:]
        
        # Get bikes data
        bikes_ref = db.reference('bikes_data')
        bikes_data = bikes_ref.order_by_key().limit_to_last(50).get()
        
        if bikes_data:
            # Get latest reading per station
            stations = {}
            for v in bikes_data.values():
                name = v.get('station_name', 'Unknown')
                stations[name] = v
            result['bikes'] = list(stations.values())
        
        # Correlation analysis (simplified)
        if noise_data and bikes_data:
            scatter_data = []
            bike_usage = []
            noise_levels = []
            
            for bike in bikes_data.values():
                if bike.get('total_capacity', 0) > 0:
                    usage = 1 - (bike.get('bikes_available', 0) / bike['total_capacity'])
                    # Find matching noise (simplified)
                    bike_usage.append(usage * 100)
                    noise_levels.append(np.mean(amplitudes) if amplitudes else 0)
                    scatter_data.append({'x': usage * 100, 'y': np.mean(amplitudes) if amplitudes else 0})
            
            if len(bike_usage) >= 2:
                corr = np.corrcoef(bike_usage, noise_levels)[0, 1] if len(set(noise_levels)) > 1 else 0
                result['correlation'] = {
                    'value': corr if not np.isnan(corr) else 0,
                    'interpretation': 'Positive correlation suggests higher activity = more noise' if corr > 0.1 else 'No significant correlation detected',
                    'scatter_data': scatter_data[:20]
                }
    
    except Exception as e:
        print(f"Error: {e}")
        result['alerts'].append({'type': 'error', 'message': str(e)})
    
    return jsonify(result)

def run_dashboard(host='0.0.0.0', port=5000):
    """Run the dashboard server"""
    print("\n" + "="*60)
    print("URBAN NOISE MONITOR - DASHBOARD")
    print("="*60)
    print(f"\n🌐 Starting web server...")
    print(f"   Open: http://localhost:{port}")
    print(f"   Press Ctrl+C to stop\n")
    
    app.run(host=host, port=port, debug=False)

if __name__ == "__main__":
    run_dashboard()
