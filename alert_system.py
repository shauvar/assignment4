"""
Assignment 4 - Task 3: Extra Feature - Noise Alert System
CS7NS4 - Urban Computing Application

EXTRA TASK: Intelligent Noise Alert System with Emulated Actuation

This module implements:
1. Real-time noise monitoring with configurable thresholds
2. Multi-level alert system (info, warning, critical)
3. Emulated actuation via:
   - Console notifications
   - Log file output
   - Webhook simulation (for smart device integration)
   - Email notification simulation

Motivation:
- Urban noise pollution affects health and quality of life
- Automated alerts help identify problematic noise periods
- Actuation enables integration with smart building systems
  (e.g., automatically closing windows when noise is high)
"""

import firebase_admin
from firebase_admin import credentials, db
from datetime import datetime, timedelta
import numpy as np
import json
import time
import sys
import os

# Alert Configuration
ALERT_CONFIG = {
    'quiet_threshold': 0.1,      # Below this = quiet
    'moderate_threshold': 0.3,   # Below this = moderate
    'loud_threshold': 0.5,       # Below this = loud, above = very loud
    'spike_std_threshold': 2.0,  # Z-score for spike detection
    'sustained_loud_seconds': 30, # Duration for sustained alert
    'check_interval': 5          # Seconds between checks
}

# Emulated actuator states
ACTUATOR_STATES = {
    'window_closed': False,
    'noise_barrier_active': False,
    'notification_sent': False,
    'smart_speaker_muted': False
}

def init_firebase():
    """Initialize Firebase connection"""
    try:
        firebase_admin.get_app()
    except ValueError:
        cred = credentials.Certificate('serviceAccountKey.json')
        firebase_admin.initialize_app(cred, {
            'databaseURL': 'https://urban-noise-monitoring-e705a-default-rtdb.europe-west1.firebasedatabase.app/'
        })

# ============================================================
# ALERT CLASSIFICATION
# ============================================================

def classify_noise_level(amplitude):
    """Classify noise level for alerts"""
    if amplitude < ALERT_CONFIG['quiet_threshold']:
        return 'quiet', '🟢'
    elif amplitude < ALERT_CONFIG['moderate_threshold']:
        return 'moderate', '🟡'
    elif amplitude < ALERT_CONFIG['loud_threshold']:
        return 'loud', '🟠'
    else:
        return 'very_loud', '🔴'

def calculate_alert_level(current_amp, recent_amps):
    """
    Determine alert level based on current and recent noise
    
    Alert Levels:
    - INFO: General notification, no action needed
    - WARNING: Elevated noise, consider action
    - CRITICAL: Immediate attention required
    """
    level, icon = classify_noise_level(current_amp)
    
    alert = {
        'level': 'INFO',
        'noise_class': level,
        'icon': icon,
        'amplitude': current_amp,
        'message': '',
        'actions': []
    }
    
    if level == 'quiet':
        alert['message'] = 'Noise levels are comfortable'
        return alert
    
    if level == 'moderate':
        alert['level'] = 'INFO'
        alert['message'] = 'Moderate background noise detected'
        return alert
    
    if level == 'loud':
        alert['level'] = 'WARNING'
        alert['message'] = 'Noise levels are elevated'
        alert['actions'] = ['Consider closing windows', 'Check noise source']
        
        # Check if sustained
        if recent_amps and len(recent_amps) > 10:
            loud_count = sum(1 for a in recent_amps[-30:] if a > ALERT_CONFIG['moderate_threshold'])
            if loud_count > 20:
                alert['level'] = 'CRITICAL'
                alert['message'] = 'Sustained high noise detected!'
                alert['actions'].append('Activate noise mitigation')
        
        return alert
    
    # Very loud
    alert['level'] = 'CRITICAL'
    alert['message'] = '⚠️ VERY HIGH NOISE LEVEL!'
    alert['actions'] = [
        'Immediately reduce exposure',
        'Close windows',
        'Activate noise barrier',
        'Consider leaving area'
    ]
    
    return alert

def detect_sudden_spike(current_amp, recent_amps):
    """Detect sudden noise spikes"""
    if len(recent_amps) < 5:
        return None
    
    mean = np.mean(recent_amps)
    std = np.std(recent_amps)
    
    if std == 0:
        return None
    
    z_score = (current_amp - mean) / std
    
    if z_score > ALERT_CONFIG['spike_std_threshold']:
        return {
            'type': 'SPIKE_DETECTED',
            'z_score': round(z_score, 2),
            'amplitude': current_amp,
            'baseline': round(mean, 4),
            'message': f'Sudden noise spike detected! {z_score:.1f}σ above baseline'
        }
    
    return None

# ============================================================
# EMULATED ACTUATORS
# ============================================================

def actuate_window_control(close=True):
    """
    EMULATED: Smart window actuator
    In real system: Would send command to smart window motor
    """
    action = 'CLOSE' if close else 'OPEN'
    ACTUATOR_STATES['window_closed'] = close
    
    log_actuation('WINDOW_CONTROL', {
        'action': action,
        'success': True,
        'timestamp': datetime.now().isoformat()
    })
    
    print(f"   🪟 [ACTUATOR] Window {action} command sent")
    return True

def actuate_noise_barrier(activate=True):
    """
    EMULATED: Noise barrier activation
    In real system: Would control acoustic panels or white noise generator
    """
    action = 'ACTIVATE' if activate else 'DEACTIVATE'
    ACTUATOR_STATES['noise_barrier_active'] = activate
    
    log_actuation('NOISE_BARRIER', {
        'action': action,
        'success': True,
        'timestamp': datetime.now().isoformat()
    })
    
    print(f"   🔊 [ACTUATOR] Noise barrier {action}D")
    return True

def actuate_notification(alert):
    """
    EMULATED: Send notification to user's device
    In real system: Would use push notification service (FCM, APNs)
    """
    ACTUATOR_STATES['notification_sent'] = True
    
    notification = {
        'title': f'Noise Alert: {alert["level"]}',
        'body': alert['message'],
        'data': {
            'amplitude': alert['amplitude'],
            'actions': alert['actions']
        },
        'timestamp': datetime.now().isoformat()
    }
    
    log_actuation('NOTIFICATION', notification)
    
    print(f"   📱 [ACTUATOR] Push notification sent: {alert['message']}")
    return True

def actuate_smart_speaker(mute=True):
    """
    EMULATED: Smart speaker control
    In real system: Would integrate with Google Home / Alexa API
    """
    action = 'MUTE' if mute else 'UNMUTE'
    ACTUATOR_STATES['smart_speaker_muted'] = mute
    
    log_actuation('SMART_SPEAKER', {
        'action': action,
        'timestamp': datetime.now().isoformat()
    })
    
    print(f"   🔈 [ACTUATOR] Smart speaker {action}D")
    return True

def actuate_webhook(alert, url='http://example.com/webhook'):
    """
    EMULATED: Webhook call for external integrations
    In real system: Would POST to actual webhook endpoint
    """
    payload = {
        'event': 'noise_alert',
        'level': alert['level'],
        'data': alert,
        'timestamp': datetime.now().isoformat()
    }
    
    log_actuation('WEBHOOK', {
        'url': url,
        'payload': payload,
        'status': 'simulated_success'
    })
    
    print(f"   🌐 [ACTUATOR] Webhook called: {url}")
    return True

def log_actuation(actuator_type, data):
    """Log actuation events to file and Firebase"""
    log_entry = {
        'actuator': actuator_type,
        'data': data,
        'timestamp': datetime.now().isoformat()
    }
    
    # Log to file
    with open('actuation_log.json', 'a') as f:
        f.write(json.dumps(log_entry) + '\n')
    
    # Log to Firebase
    try:
        ref = db.reference('actuation_log')
        ref.push(log_entry)
    except Exception as e:
        pass  # Silent fail for logging

# ============================================================
# ALERT RESPONSE SYSTEM
# ============================================================

def respond_to_alert(alert, spike=None):
    """
    Execute appropriate actions based on alert level
    This is the main actuation decision logic
    """
    print(f"\n{alert['icon']} ALERT: {alert['level']} - {alert['message']}")
    
    if spike:
        print(f"   ⚡ SPIKE: {spike['message']}")
    
    # INFO level - just notify
    if alert['level'] == 'INFO':
        if alert['noise_class'] == 'moderate':
            # Log but don't actuate
            pass
        return
    
    # WARNING level - send notification, consider actions
    if alert['level'] == 'WARNING':
        actuate_notification(alert)
        
        # If this is a spike, mute smart speaker temporarily
        if spike:
            actuate_smart_speaker(mute=True)
        
        print(f"   Recommended actions: {', '.join(alert['actions'])}")
        return
    
    # CRITICAL level - full actuation
    if alert['level'] == 'CRITICAL':
        print("   🚨 EXECUTING CRITICAL RESPONSE:")
        
        # Send urgent notification
        actuate_notification(alert)
        
        # Close windows
        actuate_window_control(close=True)
        
        # Activate noise barrier
        actuate_noise_barrier(activate=True)
        
        # Mute smart speaker
        actuate_smart_speaker(mute=True)
        
        # Call external webhook
        actuate_webhook(alert)
        
        # Log to Firebase alerts
        try:
            ref = db.reference('alerts')
            ref.push({
                'alert': alert,
                'spike': spike,
                'timestamp': datetime.now().isoformat(),
                'actions_taken': list(ACTUATOR_STATES.keys())
            })
        except Exception as e:
            pass

def reset_actuators_if_quiet(recent_amps, window=30):
    """Reset actuators when noise returns to normal"""
    if len(recent_amps) < window:
        return
    
    # Check if recent readings are all quiet
    recent = recent_amps[-window:]
    if all(a < ALERT_CONFIG['moderate_threshold'] for a in recent):
        
        if ACTUATOR_STATES['window_closed']:
            print("\n   ✅ Noise levels normalized - resetting actuators")
            actuate_window_control(close=False)
            actuate_noise_barrier(activate=False)
            actuate_smart_speaker(mute=False)

# ============================================================
# MONITORING LOOP
# ============================================================

def monitor_noise_realtime():
    """
    Main monitoring loop - continuously checks noise and triggers alerts
    """
    print("\n" + "="*60)
    print("NOISE ALERT SYSTEM - REAL-TIME MONITORING")
    print("="*60)
    print(f"\nThresholds:")
    print(f"   Quiet: < {ALERT_CONFIG['quiet_threshold']}")
    print(f"   Moderate: < {ALERT_CONFIG['moderate_threshold']}")
    print(f"   Loud: < {ALERT_CONFIG['loud_threshold']}")
    print(f"   Very Loud: >= {ALERT_CONFIG['loud_threshold']}")
    print(f"\nMonitoring every {ALERT_CONFIG['check_interval']} seconds...")
    print("Press Ctrl+C to stop\n")
    
    init_firebase()
    
    recent_amplitudes = []
    last_alert_time = None
    
    try:
        while True:
            # Fetch latest noise readings
            ref = db.reference('noise_readings')
            data = ref.order_by_key().limit_to_last(50).get()
            
            if data:
                readings = list(data.values())
                readings.sort(key=lambda x: x.get('timestamp', ''))
                
                # Get current amplitude
                current = readings[-1]
                current_amp = current.get('amplitude', 0)
                
                # Update recent history
                recent_amplitudes.append(current_amp)
                if len(recent_amplitudes) > 100:
                    recent_amplitudes = recent_amplitudes[-100:]
                
                # Calculate alert
                alert = calculate_alert_level(current_amp, recent_amplitudes)
                
                # Check for spike
                spike = detect_sudden_spike(current_amp, recent_amplitudes[:-1])
                
                # Rate limit alerts (max once per 30 seconds)
                now = datetime.now()
                should_alert = (
                    alert['level'] in ['WARNING', 'CRITICAL'] or spike
                ) and (
                    last_alert_time is None or 
                    (now - last_alert_time).seconds > 30
                )
                
                # Respond to alert
                if should_alert:
                    respond_to_alert(alert, spike)
                    last_alert_time = now
                else:
                    # Status update
                    print(f"[{now.strftime('%H:%M:%S')}] {alert['icon']} Amplitude: {current_amp:.4f} ({alert['noise_class']})", end='\r')
                
                # Check if we can reset actuators
                reset_actuators_if_quiet(recent_amplitudes)
            
            time.sleep(ALERT_CONFIG['check_interval'])
            
    except KeyboardInterrupt:
        print("\n\n" + "="*60)
        print("Monitoring stopped")
        print("="*60)
        print(f"\nFinal actuator states:")
        for actuator, state in ACTUATOR_STATES.items():
            print(f"   {actuator}: {state}")

def simulate_alert_demo():
    """
    Demo mode - simulates various noise scenarios to demonstrate alerts
    """
    print("\n" + "="*60)
    print("NOISE ALERT SYSTEM - DEMO MODE")
    print("="*60)
    print("\nThis demo simulates various noise scenarios...")
    
    init_firebase()
    
    scenarios = [
        ("Quiet environment", 0.05, None),
        ("Normal background noise", 0.15, None),
        ("Elevated noise", 0.35, None),
        ("Sudden spike!", 0.8, {'type': 'SPIKE', 'z_score': 3.2}),
        ("Critical sustained noise", 0.6, None),
        ("Returning to normal", 0.08, None),
    ]
    
    recent = [0.1] * 20  # Baseline
    
    for scenario_name, amplitude, spike in scenarios:
        print(f"\n{'='*40}")
        print(f"SCENARIO: {scenario_name}")
        print(f"{'='*40}")
        
        recent.append(amplitude)
        alert = calculate_alert_level(amplitude, recent)
        
        if spike:
            spike['amplitude'] = amplitude
            spike['baseline'] = 0.1
            spike['message'] = f'Sudden spike! {spike["z_score"]}σ above baseline'
        
        respond_to_alert(alert, spike)
        
        time.sleep(2)
    
    print("\n" + "="*60)
    print("DEMO COMPLETE")
    print("="*60)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == '--demo':
        simulate_alert_demo()
    else:
        monitor_noise_realtime()
