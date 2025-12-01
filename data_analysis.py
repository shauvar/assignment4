"""
Assignment 4 - Task 1: Data Fusion and Analysis
CS7NS4 - Urban Computing Application

This module performs:
1. Data fusion between noise readings and Dublin Bikes data
2. Time-series analysis of noise levels
3. Correlation analysis between urban activity (bikes) and noise
4. Noise classification and statistics

Algorithms used:
- Moving Average: Smooths noise data to identify trends
- Z-Score: Detects anomalous noise spikes
- Pearson Correlation: Measures relationship between bike activity and noise
- Time-based Aggregation: Groups data by time windows for analysis
"""

import firebase_admin
from firebase_admin import credentials, db
from datetime import datetime, timedelta
from collections import defaultdict
import numpy as np
import json
import sys
import os

# Initialize Firebase
def init_firebase():
    """Initialize Firebase connection"""
    try:
        # Check if already initialized
        firebase_admin.get_app()
    except ValueError:
        cred = credentials.Certificate('serviceAccountKey.json')
        firebase_admin.initialize_app(cred, {
            'databaseURL': 'https://urban-noise-monitoring-e705a-default-rtdb.europe-west1.firebasedatabase.app/'
        })
    print("✅ Firebase connected")

# ============================================================
# DATA RETRIEVAL FUNCTIONS
# ============================================================

def get_noise_data(location=None, limit=1000):
    """
    Retrieve noise readings from Firebase
    
    Args:
        location: Filter by location (optional)
        limit: Maximum number of records
    
    Returns:
        List of noise reading dictionaries
    """
    ref = db.reference('noise_readings')
    data = ref.get()
    
    if not data:
        return []
    
    readings = []
    for key, value in data.items():
        if location and value.get('location', '').lower() != location.lower():
            continue
        value['id'] = key
        readings.append(value)
    
    # Sort by timestamp
    readings.sort(key=lambda x: x.get('timestamp', ''))
    
    return readings[:limit]

def get_bikes_data(limit=500):
    """
    Retrieve Dublin Bikes data from Firebase
    
    Returns:
        List of bike station reading dictionaries
    """
    ref = db.reference('bikes_data')
    data = ref.get()
    
    if not data:
        return []
    
    readings = []
    for key, value in data.items():
        value['id'] = key
        readings.append(value)
    
    # Sort by timestamp
    readings.sort(key=lambda x: x.get('timestamp', ''))
    
    return readings[:limit]

# ============================================================
# ANALYSIS ALGORITHMS
# ============================================================

def calculate_moving_average(amplitudes, window_size=10):
    """
    Calculate moving average to smooth noise data
    
    Algorithm: Simple Moving Average (SMA)
    - Averages values over a sliding window
    - Reduces noise/spikes to show underlying trend
    
    Args:
        amplitudes: List of amplitude values
        window_size: Number of samples to average
    
    Returns:
        List of smoothed values
    """
    if len(amplitudes) < window_size:
        return amplitudes
    
    smoothed = []
    for i in range(len(amplitudes)):
        start = max(0, i - window_size // 2)
        end = min(len(amplitudes), i + window_size // 2 + 1)
        window = amplitudes[start:end]
        smoothed.append(sum(window) / len(window))
    
    return smoothed

def detect_noise_spikes(amplitudes, threshold_std=2.0):
    """
    Detect anomalous noise spikes using Z-score
    
    Algorithm: Z-Score Anomaly Detection
    - Calculates how many standard deviations each value is from mean
    - Values beyond threshold are flagged as spikes
    
    Args:
        amplitudes: List of amplitude values
        threshold_std: Number of standard deviations for spike detection
    
    Returns:
        List of (index, amplitude, z_score) tuples for spikes
    """
    if len(amplitudes) < 2:
        return []
    
    mean = np.mean(amplitudes)
    std = np.std(amplitudes)
    
    if std == 0:
        return []
    
    spikes = []
    for i, amp in enumerate(amplitudes):
        z_score = (amp - mean) / std
        if abs(z_score) > threshold_std:
            spikes.append({
                'index': i,
                'amplitude': amp,
                'z_score': round(z_score, 2)
            })
    
    return spikes

def classify_noise_level(amplitude):
    """
    Classify noise level based on amplitude
    
    Classification based on normalized amplitude (0-1):
    - Quiet: < 0.1 (equivalent to ~40 dB)
    - Moderate: 0.1-0.3 (equivalent to ~50-60 dB)
    - Loud: 0.3-0.5 (equivalent to ~60-70 dB)
    - Very Loud: > 0.5 (equivalent to >70 dB)
    """
    if amplitude < 0.1:
        return 'quiet'
    elif amplitude < 0.3:
        return 'moderate'
    elif amplitude < 0.5:
        return 'loud'
    else:
        return 'very_loud'

def aggregate_by_time_window(readings, window_minutes=5):
    """
    Aggregate noise readings into time windows
    
    Algorithm: Time-based Aggregation
    - Groups readings into fixed time windows
    - Calculates statistics per window
    
    Args:
        readings: List of noise readings
        window_minutes: Size of aggregation window
    
    Returns:
        List of aggregated window dictionaries
    """
    if not readings:
        return []
    
    windows = defaultdict(list)
    
    for reading in readings:
        try:
            ts = datetime.fromisoformat(reading['timestamp'].replace('Z', '+00:00'))
            # Round to window
            window_start = ts.replace(
                minute=(ts.minute // window_minutes) * window_minutes,
                second=0, microsecond=0
            )
            windows[window_start.isoformat()].append(reading['amplitude'])
        except (KeyError, ValueError):
            continue
    
    aggregated = []
    for window_time, amps in sorted(windows.items()):
        aggregated.append({
            'window_start': window_time,
            'count': len(amps),
            'mean_amplitude': round(np.mean(amps), 4),
            'max_amplitude': round(max(amps), 4),
            'min_amplitude': round(min(amps), 4),
            'std_amplitude': round(np.std(amps), 4)
        })
    
    return aggregated

# ============================================================
# DATA FUSION
# ============================================================

def fuse_noise_and_bikes(noise_data, bikes_data, time_tolerance_minutes=5):
    """
    Fuse noise and bike data based on temporal proximity
    
    Algorithm: Temporal Join with Nearest Match
    - For each bike reading, find noise readings within time tolerance
    - Creates combined records showing urban activity correlation
    
    Args:
        noise_data: List of noise readings
        bikes_data: List of bike station readings
        time_tolerance_minutes: Maximum time difference for matching
    
    Returns:
        List of fused records
    """
    if not noise_data or not bikes_data:
        return []
    
    fused = []
    
    for bike in bikes_data:
        try:
            bike_time = datetime.fromisoformat(bike['timestamp'].replace('Z', '+00:00'))
        except (KeyError, ValueError):
            continue
        
        # Find matching noise readings
        matching_noise = []
        for noise in noise_data:
            try:
                noise_time = datetime.fromisoformat(noise['timestamp'].replace('Z', '+00:00'))
                time_diff = abs((bike_time - noise_time).total_seconds() / 60)
                
                if time_diff <= time_tolerance_minutes:
                    matching_noise.append(noise['amplitude'])
            except (KeyError, ValueError):
                continue
        
        if matching_noise:
            fused.append({
                'timestamp': bike['timestamp'],
                'station_name': bike.get('station_name', 'Unknown'),
                'bikes_available': bike.get('bikes_available', 0),
                'empty_slots': bike.get('empty_slots', 0),
                'total_capacity': bike.get('total_capacity', 0),
                'avg_noise_amplitude': round(np.mean(matching_noise), 4),
                'max_noise_amplitude': round(max(matching_noise), 4),
                'noise_sample_count': len(matching_noise)
            })
    
    return fused

def calculate_correlation(fused_data):
    """
    Calculate Pearson correlation between bike activity and noise
    
    Algorithm: Pearson Correlation Coefficient
    - Measures linear relationship between two variables
    - Range: -1 (negative) to +1 (positive), 0 = no correlation
    
    Hypothesis: Higher bike usage (fewer available bikes) may correlate
    with higher noise levels during busy urban periods
    """
    if len(fused_data) < 3:
        return None
    
    # Use bike usage (inverse of available) as activity metric
    bike_usage = []
    noise_levels = []
    
    for record in fused_data:
        if record['total_capacity'] > 0:
            usage = 1 - (record['bikes_available'] / record['total_capacity'])
            bike_usage.append(usage)
            noise_levels.append(record['avg_noise_amplitude'])
    
    if len(bike_usage) < 3:
        return None
    
    # Calculate Pearson correlation
    correlation = np.corrcoef(bike_usage, noise_levels)[0, 1]
    
    return {
        'pearson_correlation': round(correlation, 4),
        'sample_size': len(bike_usage),
        'interpretation': interpret_correlation(correlation)
    }

def interpret_correlation(r):
    """Interpret correlation coefficient"""
    if r is None or np.isnan(r):
        return "Insufficient data"
    
    abs_r = abs(r)
    direction = "positive" if r > 0 else "negative"
    
    if abs_r < 0.1:
        strength = "negligible"
    elif abs_r < 0.3:
        strength = "weak"
    elif abs_r < 0.5:
        strength = "moderate"
    elif abs_r < 0.7:
        strength = "strong"
    else:
        strength = "very strong"
    
    return f"{strength} {direction} correlation"

# ============================================================
# MAIN ANALYSIS PIPELINE
# ============================================================

def run_full_analysis():
    """
    Run complete data analysis pipeline
    
    Returns:
        Dictionary containing all analysis results
    """
    print("\n" + "="*60)
    print("URBAN NOISE MONITORING - DATA ANALYSIS")
    print("="*60)
    
    init_firebase()
    
    results = {
        'analysis_timestamp': datetime.now().isoformat(),
        'noise_analysis': {},
        'bikes_analysis': {},
        'fusion_analysis': {},
        'alerts': []
    }
    
    # 1. Get noise data
    print("\n📊 Fetching noise data...")
    noise_data = get_noise_data()
    print(f"   Retrieved {len(noise_data)} noise readings")
    
    if noise_data:
        amplitudes = [r['amplitude'] for r in noise_data if 'amplitude' in r]
        
        # Basic statistics
        results['noise_analysis']['total_readings'] = len(noise_data)
        results['noise_analysis']['mean_amplitude'] = round(np.mean(amplitudes), 4)
        results['noise_analysis']['max_amplitude'] = round(max(amplitudes), 4)
        results['noise_analysis']['min_amplitude'] = round(min(amplitudes), 4)
        results['noise_analysis']['std_amplitude'] = round(np.std(amplitudes), 4)
        
        # Classification distribution
        classifications = [classify_noise_level(a) for a in amplitudes]
        results['noise_analysis']['classification'] = {
            'quiet': classifications.count('quiet'),
            'moderate': classifications.count('moderate'),
            'loud': classifications.count('loud'),
            'very_loud': classifications.count('very_loud')
        }
        
        # Spike detection
        spikes = detect_noise_spikes(amplitudes, threshold_std=2.0)
        results['noise_analysis']['spikes_detected'] = len(spikes)
        results['noise_analysis']['spike_details'] = spikes[:10]  # Top 10
        
        # Time aggregation
        aggregated = aggregate_by_time_window(noise_data, window_minutes=5)
        results['noise_analysis']['time_windows'] = aggregated
        
        print(f"   Mean amplitude: {results['noise_analysis']['mean_amplitude']}")
        print(f"   Spikes detected: {len(spikes)}")
    
    # 2. Get bikes data
    print("\n🚲 Fetching Dublin Bikes data...")
    bikes_data = get_bikes_data()
    print(f"   Retrieved {len(bikes_data)} bike readings")
    
    if bikes_data:
        results['bikes_analysis']['total_readings'] = len(bikes_data)
        
        # Station statistics
        stations = defaultdict(list)
        for b in bikes_data:
            stations[b.get('station_name', 'Unknown')].append(b.get('bikes_available', 0))
        
        results['bikes_analysis']['stations'] = {
            name: {
                'avg_available': round(np.mean(avail), 1),
                'reading_count': len(avail)
            }
            for name, avail in stations.items()
        }
    
    # 3. Data Fusion
    print("\n🔗 Fusing noise and bike data...")
    fused_data = fuse_noise_and_bikes(noise_data, bikes_data)
    print(f"   Created {len(fused_data)} fused records")
    
    if fused_data:
        results['fusion_analysis']['fused_records'] = len(fused_data)
        results['fusion_analysis']['sample_data'] = fused_data[:5]
        
        # Correlation analysis
        correlation = calculate_correlation(fused_data)
        if correlation:
            results['fusion_analysis']['correlation'] = correlation
            print(f"   Correlation: {correlation['pearson_correlation']} ({correlation['interpretation']})")
    
    # 4. Generate Alerts
    print("\n⚠️  Generating alerts...")
    if noise_data and results['noise_analysis']['mean_amplitude'] > 0.3:
        results['alerts'].append({
            'type': 'high_average_noise',
            'message': 'Average noise level is above moderate threshold',
            'value': results['noise_analysis']['mean_amplitude']
        })
    
    if results['noise_analysis'].get('spikes_detected', 0) > 5:
        results['alerts'].append({
            'type': 'frequent_spikes',
            'message': f"Detected {results['noise_analysis']['spikes_detected']} noise spikes",
            'severity': 'warning'
        })
    
    print(f"   Generated {len(results['alerts'])} alerts")
    
    # Save results to Firebase
    print("\n💾 Saving analysis results to Firebase...")
    try:
        analysis_ref = db.reference('analysis_results')
        analysis_ref.push(results)
        print("   ✅ Results saved to Firebase")
    except Exception as e:
        print(f"   ⚠️  Could not save to Firebase: {e}")
    
    print("\n" + "="*60)
    print("ANALYSIS COMPLETE")
    print("="*60)
    
    return results

def upload_sample_data_for_testing():
    """
    Upload sample data for testing when real data isn't available
    Supports multiple users/devices uploading simultaneously
    """
    print("\n📤 Uploading sample data for testing...")
    
    init_firebase()
    
    # Generate sample noise data
    noise_ref = db.reference('noise_readings')
    base_time = datetime.now() - timedelta(hours=1)
    
    for i in range(100):
        reading_time = base_time + timedelta(seconds=i * 1.0)
        # Simulate varying noise with some spikes
        base_amp = 0.15 + 0.05 * np.sin(i / 10)
        spike = 0.4 if i % 25 == 0 else 0
        amplitude = base_amp + np.random.uniform(-0.05, 0.05) + spike
        
        noise_ref.push({
            'timestamp': reading_time.isoformat(),
            'amplitude': round(min(amplitude, 1.0), 4),
            'location': 'Costa Coffee',
            'device': f'iPhone-{np.random.randint(1, 4)}',  # Multiple users
            'offset_seconds': float(i)
        })
    
    print(f"   ✅ Uploaded 100 sample noise readings")
    
    # Generate sample bike data
    bikes_ref = db.reference('bikes_data')
    
    for i in range(20):
        reading_time = base_time + timedelta(minutes=i * 3)
        
        bikes_ref.push({
            'timestamp': reading_time.isoformat(),
            'station_id': '42',
            'station_name': 'Pearse Street',
            'near_location': 'Trinity College',
            'distance_km': 0.234,
            'bikes_available': np.random.randint(5, 20),
            'empty_slots': np.random.randint(5, 15),
            'total_capacity': 25,
            'latitude': 53.3438,
            'longitude': -6.2546,
            'data_source': 'CityBikes API'
        })
    
    print(f"   ✅ Uploaded 20 sample bike readings")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == '--sample':
        upload_sample_data_for_testing()
    
    results = run_full_analysis()
    
    # Print summary
    print("\n📋 SUMMARY:")
    print(json.dumps(results, indent=2, default=str))
