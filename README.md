# Urban Noise Monitoring Application
## CS7NS4 - Assignment 4
### Trinity College Dublin

---

## Overview

This application is a complete urban computing solution that:
1. **Fuses and analyzes** noise sensor data with Dublin Bikes open data
2. **Visualizes** real-time noise levels through a web dashboard
3. **Actuates** (emulated) based on noise alerts - closes windows, activates barriers, sends notifications

---

## Project Structure

```
assignment4/
├── main.py              # Main entry point with menu
├── data_analysis.py     # Task 1: Data fusion and analysis
├── dashboard.py         # Task 2: Web visualization
├── alert_system.py      # Task 3: Alert system with actuation
├── serviceAccountKey.json  # Firebase credentials (required)
├── actuation_log.json   # Log of emulated actuations
└── README.md            # This file
```

---

## Prerequisites

### Python Packages
```bash
pip3 install firebase-admin numpy flask requests
```

### Firebase Setup
1. Ensure `serviceAccountKey.json` is in the project directory
2. Firebase Realtime Database should contain:
   - `noise_readings/` - Noise data from Assignment 3
   - `bikes_data/` - Dublin Bikes data from Assignment 3

---

## How to Run

### Quick Start
```bash
cd assignment4
python main.py
```
This opens an interactive menu.

### Individual Commands

**Task 1 - Data Analysis:**
```bash
python main.py analysis
```

**Task 2 - Web Dashboard:**
```bash
python main.py dashboard
# Then open http://localhost:5000
```

**Task 3 - Alert Monitoring:**
```bash
python main.py alerts
```

**Demo Mode (for presentation):**
```bash
python main.py demo
```

**Upload Sample Data:**
```bash
python main.py sample
```

---

## Task Descriptions

### Task 1: Data Fusion and Analysis

**Algorithms Used:**
- **Moving Average (SMA):** Smooths noise data to identify trends
- **Z-Score Anomaly Detection:** Identifies sudden noise spikes
- **Pearson Correlation:** Measures relationship between bike activity and noise
- **Time-based Aggregation:** Groups data into 5-minute windows

**Data Fusion:**
- Joins noise and bike data based on temporal proximity (±5 minutes)
- Creates combined records showing urban activity correlation

**Output:**
- Statistics (mean, max, min, std deviation)
- Noise classification distribution
- Spike detection results
- Correlation analysis
- Results saved to Firebase `analysis_results/`

### Task 2: Data Visualization

**Dashboard Features:**
- Real-time noise level display with color coding
- Historical noise chart with moving average overlay
- Dublin Bikes availability near monitoring sites
- Correlation scatter plot
- Active alerts panel
- Auto-refresh every 10 seconds

**Technologies:**
- Flask web server
- Chart.js for visualizations
- Responsive CSS design

### Task 3: Extra Feature - Alert System

**Alert Levels:**
- **INFO:** General notification, no action
- **WARNING:** Elevated noise, send notification
- **CRITICAL:** High noise, full actuation response

**Emulated Actuators:**
1. **Window Control:** Automatically close windows when noise is high
2. **Noise Barrier:** Activate acoustic panels or white noise
3. **Push Notifications:** Alert user's mobile device
4. **Smart Speaker:** Mute speaker during high noise
5. **Webhook:** Call external services for integrations

**Actuation Logic:**
- INFO → Log only
- WARNING → Send notification + mute speaker
- CRITICAL → All actuators activated

---

## Demonstration (2-minute script)

1. **Start** (15 sec): "This is my urban noise monitoring application..."
2. **Analysis** (30 sec): Run `python main.py analysis` - show fusion and correlation
3. **Dashboard** (45 sec): Show web dashboard with charts and real-time data
4. **Alerts** (30 sec): Run `python main.py demo` - demonstrate alert scenarios

---

## Firebase Data Structure

```
urban-noise-monitoring/
├── noise_readings/
│   └── {key}/
│       ├── timestamp
│       ├── amplitude
│       ├── location
│       └── device
├── bikes_data/
│   └── {key}/
│       ├── timestamp
│       ├── station_name
│       ├── bikes_available
│       └── ...
├── analysis_results/
│   └── {key}/
│       ├── analysis_timestamp
│       ├── noise_analysis
│       ├── bikes_analysis
│       └── fusion_analysis
├── actuation_log/
│   └── {key}/
│       ├── actuator
│       ├── data
│       └── timestamp
└── alerts/
    └── {key}/
        ├── level
        ├── message
        └── actions_taken
```

---

## AI Tool Usage

I used Claude.ai (Sonnet 4.5) for:
- Code structure and organization
- Debugging Flask and Firebase integration
- Documentation and README formatting

The core algorithms (moving average, Z-score, correlation) and application logic were implemented based on course materials and my understanding of urban computing principles.

---

## Author

Shaurya Varma  
Student ID: 20309180  
CS7NS4 - Urban Computing  
Trinity College Dublin  
November 2025
