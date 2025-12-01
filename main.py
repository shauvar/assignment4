#!/usr/bin/env python3
"""
Assignment 4 - Urban Computing Application
CS7NS4 - Trinity College Dublin

Main entry point for the Urban Noise Monitoring Application

This application combines:
- Task 1: Data fusion and analysis (noise + Dublin Bikes)
- Task 2: Web-based visualization dashboard
- Task 3: Intelligent alert system with emulated actuation

Usage:
    python main.py              # Show menu
    python main.py analysis     # Run data analysis (Task 1)
    python main.py dashboard    # Start web dashboard (Task 2)
    python main.py alerts       # Start alert monitoring (Task 3)
    python main.py demo         # Run demonstration
"""

import sys
import os

def print_banner():
    print("""
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   🎧  URBAN NOISE MONITORING APPLICATION  🎧                  ║
║                                                               ║
║   CS7NS4 - Urban Computing                                    ║
║   Trinity College Dublin                                      ║
║   Assignment 4                                                ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
    """)

def print_menu():
    print("""
Available Commands:
───────────────────────────────────────────────────────────────
  1. analysis    - Run data fusion and analysis (Task 1)
  2. dashboard   - Start visualization dashboard (Task 2)  
  3. alerts      - Start real-time alert monitoring (Task 3)
  4. demo        - Run demonstration of all features
  5. sample      - Upload sample data for testing
  6. help        - Show detailed help
  0. exit        - Exit application
───────────────────────────────────────────────────────────────
    """)

def run_analysis():
    """Run Task 1: Data Analysis"""
    from data_analysis import run_full_analysis
    results = run_full_analysis()
    return results

def run_dashboard():
    """Run Task 2: Web Dashboard"""
    from dashboard import run_dashboard
    run_dashboard()

def run_alerts():
    """Run Task 3: Alert System"""
    from alert_system import monitor_noise_realtime
    monitor_noise_realtime()

def run_demo():
    """Run demonstration of all features"""
    print("\n" + "="*60)
    print("DEMONSTRATION MODE")
    print("="*60)
    
    print("\n📊 STEP 1: Running Data Analysis...")
    print("-"*40)
    from data_analysis import run_full_analysis
    results = run_full_analysis()
    
    print("\n⚠️ STEP 2: Demonstrating Alert System...")
    print("-"*40)
    from alert_system import simulate_alert_demo
    simulate_alert_demo()
    
    print("\n🌐 STEP 3: Dashboard Information")
    print("-"*40)
    print("To view the web dashboard, run:")
    print("   python main.py dashboard")
    print("Then open http://localhost:5000 in your browser")
    
    print("\n" + "="*60)
    print("DEMONSTRATION COMPLETE")
    print("="*60)

def upload_sample_data():
    """Upload sample data for testing"""
    from data_analysis import upload_sample_data_for_testing
    upload_sample_data_for_testing()

def show_help():
    print("""
DETAILED HELP
═════════════════════════════════════════════════════════════════

TASK 1 - Data Analysis (analysis)
─────────────────────────────────
Performs fusion and analysis of noise and Dublin Bikes data:
  • Retrieves data from Firebase
  • Calculates statistics (mean, max, std)
  • Detects noise spikes using Z-score algorithm
  • Classifies noise levels (quiet/moderate/loud/very loud)
  • Correlates bike activity with noise levels
  • Saves results back to Firebase

TASK 2 - Dashboard (dashboard)
──────────────────────────────
Starts a web server with real-time visualization:
  • Current noise level with classification
  • Historical noise chart with moving average
  • Dublin Bikes availability near monitoring sites
  • Correlation scatter plot
  • Active alerts display
  • Auto-refreshes every 10 seconds

TASK 3 - Alert System (alerts)
──────────────────────────────
Real-time monitoring with emulated actuation:
  • Monitors Firebase for new noise readings
  • Generates INFO/WARNING/CRITICAL alerts
  • Emulates smart actuators:
    - Window control (open/close)
    - Noise barrier activation
    - Push notifications
    - Smart speaker muting
    - Webhook calls

REQUIREMENTS
────────────
  • Python 3.8+
  • Firebase Admin SDK
  • Flask (for dashboard)
  • NumPy
  • serviceAccountKey.json in project directory

FIREBASE STRUCTURE
──────────────────
  noise_readings/     - Noise sensor data
  bikes_data/         - Dublin Bikes data
  analysis_results/   - Analysis output
  actuation_log/      - Actuator event log
  alerts/             - Alert history
    """)

def main():
    print_banner()
    
    # Check for command line argument
    if len(sys.argv) > 1:
        cmd = sys.argv[1].lower()
        
        if cmd == 'analysis':
            run_analysis()
        elif cmd == 'dashboard':
            run_dashboard()
        elif cmd == 'alerts':
            run_alerts()
        elif cmd == 'demo':
            run_demo()
        elif cmd == 'sample':
            upload_sample_data()
        elif cmd == 'help':
            show_help()
        else:
            print(f"Unknown command: {cmd}")
            print_menu()
        return
    
    # Interactive mode
    print_menu()
    
    while True:
        try:
            choice = input("\nEnter command (or number): ").strip().lower()
            
            if choice in ['1', 'analysis']:
                run_analysis()
            elif choice in ['2', 'dashboard']:
                run_dashboard()
            elif choice in ['3', 'alerts']:
                run_alerts()
            elif choice in ['4', 'demo']:
                run_demo()
            elif choice in ['5', 'sample']:
                upload_sample_data()
            elif choice in ['6', 'help']:
                show_help()
            elif choice in ['0', 'exit', 'quit', 'q']:
                print("\nGoodbye! 👋")
                break
            else:
                print("Invalid choice. Try again or type 'help'.")
                print_menu()
                
        except KeyboardInterrupt:
            print("\n\nGoodbye! 👋")
            break

if __name__ == "__main__":
    main()
