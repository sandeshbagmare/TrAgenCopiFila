#!/usr/bin/env python3
"""
AI Trading System - Credentials Setup Script
============================================

This script will help you set up the AI Trading System by:
1. Collecting all required and optional API credentials
2. Creating the .env configuration file
3. Initializing the database
4. Validating the setup

Run this script before starting the trading system for the first time.
"""

import os
import sys
import sqlite3
from pathlib import Path
from getpass import getpass
import re

class CredentialsSetup:
    """Interactive setup for AI Trading System credentials and configuration."""
    
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.env_file = self.project_root / ".env"
        self.env_example = self.project_root / ".env.example"
        self.data_dir = self.project_root / "data"
        
        self.credentials = {}
        self.config = {}
        
    def run_setup(self):
        """Run the complete setup process."""
        print("🤖 AI Trading System - Credentials Setup")
        print("=" * 50)
        print("This script will help you configure the AI Trading System.")
        print("You'll be asked for API keys and configuration options.")
        print("Press Enter to skip optional fields.\n")
        
        try:
            # Step 1: Collect credentials
            self._collect_required_credentials()
            self._collect_optional_credentials()
            self._collect_configuration()
            
            # Step 2: Create .env file
            self._create_env_file()
            
            # Step 3: Initialize database
            self._initialize_database()
            
            # Step 4: Validate setup
            self._validate_setup()
            
            print("\n✅ Setup completed successfully!")
            print("You can now run the trading system with: python main.py")
            
        except KeyboardInterrupt:
            print("\n\n❌ Setup cancelled by user.")
            sys.exit(1)
        except Exception as e:
            print(f"\n❌ Setup failed: {e}")
            sys.exit(1)
    
    def _collect_required_credentials(self):
        """Collect required API credentials."""
        print("📋 REQUIRED CREDENTIALS")
        print("-" * 25)
        
        print("\n🔑 Upstox API Credentials (Required for live trading)")
        print("Get these from: https://developer.upstox.com/")
        
        while True:
            upstox_key = input("Upstox API Key: ").strip()
            if upstox_key:
                self.credentials['UPSTOX_API_KEY'] = upstox_key
                break
            else:
                print("⚠️  Upstox API Key is required for live trading. Enter a key or press Ctrl+C to exit.")
        
        while True:
            upstox_secret = getpass("Upstox API Secret (hidden): ").strip()
            if upstox_secret:
                self.credentials['UPSTOX_API_SECRET'] = upstox_secret
                break
            else:
                print("⚠️  Upstox API Secret is required for live trading.")
    
    def _collect_optional_credentials(self):
        """Collect optional API credentials."""
        print("\n📋 OPTIONAL CREDENTIALS")
        print("-" * 25)
        print("These enhance the system but are not required to run.")
        
        # Gemini AI
        print("\n🧠 Google Gemini AI (Optional)")
        print("Get API key from: https://makersuite.google.com/app/apikey")
        gemini_key = input("Gemini API Key (press Enter to skip): ").strip()
        if gemini_key:
            self.credentials['GEMINI_API_KEY'] = gemini_key
            
            # Gemini rate limit
            while True:
                try:
                    rate_limit = input("Gemini Rate Limit (requests per minute, default 60): ").strip()
                    if not rate_limit:
                        rate_limit = "60"
                    self.credentials['GEMINI_RATE_LIMIT'] = str(int(rate_limit))
                    break
                except ValueError:
                    print("Please enter a valid number.")
        
        # Azure OpenAI
        print("\n🔮 Azure OpenAI (Optional)")
        print("Get credentials from Azure Portal")
        azure_key = input("Azure OpenAI API Key (press Enter to skip): ").strip()
        if azure_key:
            self.credentials['AZURE_OPENAI_KEY'] = azure_key
            azure_endpoint = input("Azure OpenAI Endpoint: ").strip()
            if azure_endpoint:
                self.credentials['AZURE_OPENAI_ENDPOINT'] = azure_endpoint
        
        # Email for alerts
        print("\n📧 Email Notifications (Optional)")
        email = input("Email for alerts (press Enter to skip): ").strip()
        if email and self._validate_email(email):
            self.credentials['ALERT_EMAIL'] = email
        elif email:
            print("⚠️  Invalid email format, skipping.")
    
    def _collect_configuration(self):
        """Collect system configuration."""
        print("\n⚙️  SYSTEM CONFIGURATION")
        print("-" * 25)
        
        # Trading mode
        print("\nTrading Mode:")
        print("1. stocks - Trade stocks")
        print("2. futures - Trade futures")
        print("3. options - Trade options")
        print("4. intraday - Intraday trading")
        
        while True:
            mode_choice = input("Select trading mode (1-4, default 1): ").strip()
            if not mode_choice:
                mode_choice = "1"
            
            mode_map = {"1": "stocks", "2": "futures", "3": "options", "4": "intraday"}
            if mode_choice in mode_map:
                self.config['ACTIVE_TRADING_MODE'] = mode_map[mode_choice]
                break
            else:
                print("Please enter 1, 2, 3, or 4.")
        
        # Auto-start trading
        auto_start = input("Auto-start trading on system startup? (y/N): ").strip().lower()
        self.config['AUTO_START_TRADING'] = "true" if auto_start == 'y' else "false"
        
        # Auto-train ML models
        auto_train = input("Auto-train ML models on startup? (Y/n): ").strip().lower()
        self.config['AUTO_TRAIN_ON_STARTUP'] = "false" if auto_train == 'n' else "true"
        
        # Log level
        print("\nLog Level:")
        print("1. DEBUG - Detailed logging")
        print("2. INFO - Standard logging (recommended)")
        print("3. WARNING - Warnings and errors only")
        print("4. ERROR - Errors only")
        
        while True:
            log_choice = input("Select log level (1-4, default 2): ").strip()
            if not log_choice:
                log_choice = "2"
            
            log_map = {"1": "DEBUG", "2": "INFO", "3": "WARNING", "4": "ERROR"}
            if log_choice in log_map:
                self.config['LOG_LEVEL'] = log_map[log_choice]
                break
            else:
                print("Please enter 1, 2, 3, or 4.")
        
        # Risk management settings
        print("\n🛡️  Risk Management (press Enter for defaults)")
        
        risk_per_trade = input("Max risk per trade % (default 0.5): ").strip()
        if risk_per_trade:
            try:
                self.config['MAX_RISK_PER_TRADE'] = str(float(risk_per_trade) / 100)
            except ValueError:
                self.config['MAX_RISK_PER_TRADE'] = "0.005"
        else:
            self.config['MAX_RISK_PER_TRADE'] = "0.005"
        
        daily_loss = input("Daily loss cap % (default 3): ").strip()
        if daily_loss:
            try:
                self.config['DAILY_LOSS_CAP'] = str(float(daily_loss) / 100)
            except ValueError:
                self.config['DAILY_LOSS_CAP'] = "0.03"
        else:
            self.config['DAILY_LOSS_CAP'] = "0.03"
        
        max_position = input("Max position size % (default 5): ").strip()
        if max_position:
            try:
                self.config['MAX_POSITION_SIZE'] = str(float(max_position) / 100)
            except ValueError:
                self.config['MAX_POSITION_SIZE'] = "0.05"
        else:
            self.config['MAX_POSITION_SIZE'] = "0.05"
        
        # Intraday specific settings
        if self.config['ACTIVE_TRADING_MODE'] == 'intraday':
            print("\n📈 Intraday Trading Settings")
            
            leverage = input("Intraday leverage (default 5): ").strip()
            if leverage:
                try:
                    self.config['INTRADAY_LEVERAGE'] = str(int(leverage))
                except ValueError:
                    self.config['INTRADAY_LEVERAGE'] = "5"
            else:
                self.config['INTRADAY_LEVERAGE'] = "5"
            
            square_off = input("Square-off time (HH:MM, default 15:15): ").strip()
            if square_off and self._validate_time(square_off):
                self.config['INTRADAY_SQUARE_OFF_TIME'] = square_off
            else:
                self.config['INTRADAY_SQUARE_OFF_TIME'] = "15:15"
    
    def _create_env_file(self):
        """Create the .env file with collected credentials and configuration."""
        print("\n📝 Creating .env file...")
        
        env_content = []
        env_content.append("# AI Trading System Configuration")
        env_content.append("# Generated by setup_credentials.py")
        env_content.append(f"# Created: {self._get_timestamp()}")
        env_content.append("")
        
        # Required credentials
        env_content.append("# API Keys (Required)")
        env_content.append(f"UPSTOX_API_KEY={self.credentials['UPSTOX_API_KEY']}")
        env_content.append(f"UPSTOX_API_SECRET={self.credentials['UPSTOX_API_SECRET']}")
        env_content.append("")
        
        # Optional credentials
        env_content.append("# AI Enhancement (Optional)")
        env_content.append(f"GEMINI_API_KEY={self.credentials.get('GEMINI_API_KEY', '')}")
        env_content.append(f"GEMINI_RATE_LIMIT={self.credentials.get('GEMINI_RATE_LIMIT', '60')}")
        env_content.append(f"AZURE_OPENAI_KEY={self.credentials.get('AZURE_OPENAI_KEY', '')}")
        env_content.append(f"AZURE_OPENAI_ENDPOINT={self.credentials.get('AZURE_OPENAI_ENDPOINT', '')}")
        env_content.append("")
        
        # Database configuration
        env_content.append("# Database Configuration")
        env_content.append("DATABASE_URL=sqlite:///data/trading_system.db")
        env_content.append("REDIS_URL=redis://localhost:6379")
        env_content.append("")
        
        # Trading configuration
        env_content.append("# Trading Configuration")
        env_content.append(f"ACTIVE_TRADING_MODE={self.config['ACTIVE_TRADING_MODE']}")
        env_content.append(f"AUTO_START_TRADING={self.config['AUTO_START_TRADING']}")
        env_content.append(f"LOG_LEVEL={self.config['LOG_LEVEL']}")
        env_content.append("")
        
        # Intraday settings
        if self.config['ACTIVE_TRADING_MODE'] == 'intraday':
            env_content.append("# Intraday Trading Parameters")
            env_content.append(f"INTRADAY_LEVERAGE={self.config['INTRADAY_LEVERAGE']}")
            env_content.append(f"INTRADAY_SQUARE_OFF_TIME={self.config['INTRADAY_SQUARE_OFF_TIME']}")
            env_content.append("")
        
        # Risk management
        env_content.append("# Risk Management")
        env_content.append(f"MAX_RISK_PER_TRADE={self.config['MAX_RISK_PER_TRADE']}")
        env_content.append(f"DAILY_LOSS_CAP={self.config['DAILY_LOSS_CAP']}")
        env_content.append(f"MAX_POSITION_SIZE={self.config['MAX_POSITION_SIZE']}")
        env_content.append("")
        
        # ML configuration
        env_content.append("# ML Configuration")
        env_content.append(f"AUTO_TRAIN_ON_STARTUP={self.config['AUTO_TRAIN_ON_STARTUP']}")
        env_content.append("RETRAIN_INTERVAL_HOURS=24")
        env_content.append("MIN_ACCURACY_THRESHOLD=0.55")
        env_content.append("")
        
        # Monitoring
        env_content.append("# Monitoring")
        env_content.append("ENABLE_PROMETHEUS=true")
        env_content.append("ENABLE_ALERTS=true")
        env_content.append(f"ALERT_EMAIL={self.credentials.get('ALERT_EMAIL', '')}")
        
        # Write to file
        with open(self.env_file, 'w') as f:
            f.write('\n'.join(env_content))
        
        print(f"✅ .env file created: {self.env_file}")
    
    def _initialize_database(self):
        """Initialize the SQLite database."""
        print("\n🗄️  Initializing database...")
        
        # Create data directory
        self.data_dir.mkdir(exist_ok=True)
        
        # Create database file
        db_path = self.data_dir / "trading_system.db"
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Create basic tables
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    price REAL NOT NULL,
                    timestamp DATETIME NOT NULL,
                    order_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    source_agent TEXT NOT NULL
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS market_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    price REAL NOT NULL,
                    volume INTEGER NOT NULL,
                    timestamp DATETIME NOT NULL
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS risk_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    description TEXT NOT NULL,
                    timestamp DATETIME NOT NULL
                )
            ''')
            
            conn.commit()
            conn.close()
            
            print(f"✅ Database initialized: {db_path}")
            
        except Exception as e:
            print(f"❌ Database initialization failed: {e}")
            raise
    
    def _validate_setup(self):
        """Validate the setup by testing imports and configuration."""
        print("\n🔍 Validating setup...")
        
        # Test if .env file exists and is readable
        if not self.env_file.exists():
            raise Exception(".env file was not created")
        
        # Test if database exists
        db_path = self.data_dir / "trading_system.db"
        if not db_path.exists():
            raise Exception("Database was not created")
        
        # Test basic imports
        try:
            sys.path.append(str(self.project_root / "src"))
            from config.trading_config import TradingConfig
            config = TradingConfig()
            
            # Test if credentials are loaded
            if not config.UPSTOX_API_KEY:
                raise Exception("Upstox API key not loaded from .env")
            
            print("✅ Configuration validation passed")
            
        except ImportError as e:
            print(f"⚠️  Import test failed: {e}")
            print("This might be normal if dependencies aren't installed yet.")
        except Exception as e:
            raise Exception(f"Configuration validation failed: {e}")
    
    def _validate_email(self, email):
        """Validate email format."""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    def _validate_time(self, time_str):
        """Validate time format (HH:MM)."""
        pattern = r'^([01]?[0-9]|2[0-3]):[0-5][0-9]$'
        return re.match(pattern, time_str) is not None
    
    def _get_timestamp(self):
        """Get current timestamp."""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def main():
    """Main function."""
    setup = CredentialsSetup()
    setup.run_setup()

if __name__ == "__main__":
    main()