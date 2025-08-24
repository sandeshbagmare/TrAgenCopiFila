# 🚀 AI Trading System - Complete Setup & Configuration Guide

## 📋 Table of Contents
- [System Requirements](#system-requirements)
- [Installation Guide](#installation-guide)
- [Configuration Setup](#configuration-setup)
- [Trading Modes](#trading-modes)
- [API Keys Setup](#api-keys-setup)
- [System Flow](#system-flow)
- [Live Trading Setup](#live-trading-setup)
- [Monitoring & Control](#monitoring--control)

---

## 🖥️ System Requirements

### **Minimum Requirements:**
- **Python**: 3.9 or higher
- **RAM**: 4GB (system uses <4GB as designed)
- **Storage**: 2GB free space
- **Internet**: Stable broadband connection
- **OS**: Windows 10/11, Linux, macOS

### **Recommended:**
- **Python**: 3.11+
- **RAM**: 8GB+
- **CPU**: 4+ cores
- **Storage**: SSD for better performance

---

## 📦 Installation Guide

### **1. Download & Setup**

#### **Windows (PowerShell):**
```powershell
# Navigate to project directory
cd ai_trading_system

# Run automated setup
./setup.bat

# Manual installation (if needed)
pip install -r requirements.txt
copy .env.example .env
```

#### **Linux/Mac (Terminal):**
```bash
# Navigate to project directory
cd ai_trading_system

# Run automated setup
chmod +x setup.sh
./setup.sh

# Manual installation (if needed)
pip install -r requirements.txt
cp .env.example .env
```

### **2. Verify Installation**
```bash
# Test basic functionality
python test_basic.py

# Should show:
# ✅ Python version: True
# ✅ Packages: True  
# ✅ Configuration: True
```

---

## ⚙️ Configuration Setup

### **Edit `.env` File**

Open `.env` file in any text editor and configure:

```env
# ==========================================
# REQUIRED FOR LIVE TRADING
# ==========================================
UPSTOX_API_KEY=your_upstox_api_key_here
UPSTOX_API_SECRET=your_upstox_api_secret_here

# ==========================================
# TRADING CONFIGURATION
# ==========================================
TRADING_MODE=paper              # Options: paper, live, hybrid
AUTO_START_TRADING=true         # Start trading automatically
LOG_LEVEL=INFO                  # Options: DEBUG, INFO, WARNING, ERROR

# ==========================================
# RISK MANAGEMENT (CRITICAL)
# ==========================================
MAX_RISK_PER_TRADE=0.005       # 0.5% max risk per trade
DAILY_LOSS_CAP=0.03            # 3% daily loss limit
MAX_POSITION_SIZE=0.05         # 5% max position size

# ==========================================
# ML CONFIGURATION
# ==========================================
AUTO_TRAIN_ON_STARTUP=true     # Auto-train models on startup
RETRAIN_INTERVAL_HOURS=24      # Retrain every 24 hours
MIN_ACCURACY_THRESHOLD=0.55    # Minimum 55% model accuracy

# ==========================================
# OPTIONAL AI ENHANCEMENT
# ==========================================
GEMINI_API_KEY=your_gemini_key_here          # Optional
AZURE_OPENAI_KEY=your_azure_key_here         # Optional
AZURE_OPENAI_ENDPOINT=your_endpoint_here     # Optional

# ==========================================
# MONITORING & ALERTS
# ==========================================
ENABLE_PROMETHEUS=true         # Enable metrics collection
ENABLE_ALERTS=true             # Enable alert system
ALERT_EMAIL=your_email@example.com  # Alert email address
```

---

## 🎯 Trading Modes

### **1. Paper Trading Mode (Default)**
```env
TRADING_MODE=paper
```
- **Purpose**: Risk-free testing and strategy validation
- **Requirements**: None (uses Yahoo Finance data)
- **Capital**: Virtual ₹10,00,000 starting capital
- **Features**: 
  - ✅ Complete strategy testing
  - ✅ Performance measurement
  - ✅ Risk management validation
  - ✅ No real money at risk

### **2. Live Trading Mode**
```env
TRADING_MODE=live
```
- **Purpose**: Real money trading
- **Requirements**: Upstox API keys (mandatory)
- **Capital**: Your actual Upstox account balance
- **Features**:
  - 🚀 Real trade execution
  - 💰 Real profit/loss
  - 🛡️ Full risk management
  - 📊 Live portfolio tracking

### **3. Hybrid Mode (Recommended)**
```env
TRADING_MODE=hybrid
```
- **Purpose**: Simultaneous paper + live trading
- **Requirements**: Upstox API keys for live component
- **Features**:
  - 📄 Paper trading for full strategy testing
  - 🚀 Live trading with scaled position sizes
  - 📊 Real-time accuracy measurement
  - 🔍 Performance comparison
  - ⚡ Risk-free validation with real execution

---

## 🔑 API Keys Setup

### **🔴 REQUIRED: Upstox API Keys (For Live Trading)**

#### **Step 1: Get Upstox Developer Account**
1. Visit: [Upstox Developer Portal](https://developer.upstox.com/)
2. Sign up/Login with your Upstox account
3. Create a new app
4. Note down:
   - **API Key**
   - **API Secret**

#### **Step 2: Configure Keys**
```env
UPSTOX_API_KEY=your_actual_api_key_here
UPSTOX_API_SECRET=your_actual_secret_here
```

#### **Step 3: Verify Connection**
```bash
# The system will auto-verify on startup
python main.py

# Look for: "✅ Upstox client initialized successfully"
```

### **🟡 OPTIONAL: AI Enhancement Keys**

#### **Gemini AI (Google)**
1. Visit: [Google AI Studio](https://makersuite.google.com/)
2. Get API key
3. Add to `.env`:
```env
GEMINI_API_KEY=your_gemini_key_here
```

#### **Azure OpenAI**
1. Create Azure OpenAI resource
2. Get endpoint and key
3. Add to `.env`:
```env
AZURE_OPENAI_KEY=your_azure_key_here
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
```

---

## 🔄 System Flow Diagram

```mermaid
graph TB
    A[🚀 System Startup] --> B[📊 Data Download]
    B --> C[⚙️ Feature Engineering]
    C --> D[🧠 ML Model Training]
    D --> E[✅ Model Validation]
    E --> F[🔄 Trading Loop Start]
    
    F --> G[📡 Market Data Ingestion]
    G --> H[🤖 Multi-Agent Analysis]
    
    H --> I[📈 Technical Agent]
    H --> J[🧠 ML Agent]
    H --> K[📊 Data Agent]
    
    I --> L[👑 Supervisor Agent]
    J --> L
    K --> L
    
    L --> M{🛡️ Risk Manager}
    M -->|✅ APPROVED| N[⚡ Execution Engine]
    M -->|❌ VETOED| O[📝 Log Veto]
    
    N --> P{Trading Mode?}
    P -->|📄 Paper| Q[📄 Paper Execution]
    P -->|🚀 Live| R[🚀 Live Execution]
    P -->|🔄 Hybrid| S[🔄 Both Executions]
    
    Q --> T[📊 Performance Tracking]
    R --> T
    S --> T
    
    T --> U[💾 Database Storage]
    U --> V[📈 Dashboard Update]
    V --> F
    
    O --> F
    
    style A fill:#e1f5fe
    style M fill:#ffebee
    style N fill:#e8f5e8
    style P fill:#fff3e0
```

## 📊 Detailed Execution Flow

### **Phase 1: System Initialization**
```
🚀 System Startup
├── 📋 Configuration Loading
├── 🔍 Startup Checks
│   ├── Python version validation
│   ├── Package availability check
│   ├── API key validation
│   └── Network connectivity test
├── 💾 Database Initialization
└── 🏗️ Component Setup
    ├── Risk Manager (Ultimate Veto Power)
    ├── Data Agent (Multi-source failover)
    ├── Technical Agent (50+ indicators)
    ├── ML Agent (Ensemble models)
    ├── Supervisor Agent (Decision maker)
    └── Execution Engine (Paper/Live/Hybrid)
```

### **Phase 2: Automated ML Training**
```
🧠 ML Pipeline
├── 📥 Data Download (2 years, top 50 stocks)
├── ⚙️ Feature Engineering (200+ features)
│   ├── Price-based features
│   ├── Technical indicators
│   ├── Statistical features
│   ├── Temporal features
│   └── Volume features
├── 🎯 Target Preparation (1d, 3d, 5d horizons)
├── 🏃 Model Training (Parallel)
│   ├── LightGBM models
│   ├── XGBoost models
│   └── Ensemble creation
├── ✅ Validation (55%+ accuracy requirement)
└── 🚀 Model Deployment
```

### **Phase 3: Trading Loop**
```
🔄 Continuous Trading
├── 📡 Market Data Update
│   ├── Yahoo Finance (Primary)
│   ├── Upstox (Secondary)
│   └── Automatic failover
├── 🤖 Multi-Agent Analysis
│   ├── Technical signals
│   ├── ML predictions
│   └── Data quality checks
├── 👑 Signal Aggregation (Supervisor)
├── 🛡️ Risk Assessment (MANDATORY)
│   ├── Position sizing check
│   ├── Daily loss limit check
│   ├── Correlation analysis
│   ├── Volatility assessment
│   ├── Portfolio concentration
│   └── Drawdown protection
├── ⚡ Trade Execution
│   ├── Paper trading simulation
│   ├── Live trade execution (if enabled)
│   └── Hybrid mode (both)
├── 📊 Performance Tracking
└── 📈 Dashboard Updates
```

---

## 🚀 Live Trading Setup

### **Prerequisites Checklist**
- ✅ Upstox account with sufficient funds
- ✅ Upstox API keys configured
- ✅ System tested in paper mode
- ✅ Risk parameters reviewed
- ✅ Monitoring setup ready

### **Step-by-Step Live Trading Activation**

#### **1. Validate Paper Trading First**
```bash
# Set to paper mode and test
TRADING_MODE=paper
python main.py

# Let it run for a few hours/days to validate strategy
# Monitor dashboard at http://localhost:8501
```

#### **2. Configure Risk Parameters**
```env
# Conservative settings for live trading
MAX_RISK_PER_TRADE=0.002    # 0.2% (more conservative)
DAILY_LOSS_CAP=0.02         # 2% daily limit
MAX_POSITION_SIZE=0.03      # 3% max position
```

#### **3. Enable Live Trading**
```env
TRADING_MODE=live           # or hybrid
AUTO_START_TRADING=false    # Manual start recommended
```

#### **4. Start with Monitoring**
```bash
python main.py

# Monitor logs carefully:
# logs/trading_system_YYYYMMDD.log
```

#### **5. Gradual Scale-Up**
```
Day 1-3:   Small positions, close monitoring
Day 4-7:   Increase position sizes gradually  
Week 2+:   Full strategy deployment
```

### **Live Trading Safety Features**

#### **🛡️ Built-in Protection**
- **Risk Manager Veto**: Can block ANY trade
- **Circuit Breakers**: Auto-halt on extreme conditions
- **Position Limits**: Maximum position sizes enforced
- **Daily Loss Caps**: Trading halts at loss limit
- **Real-time Monitoring**: Continuous system health checks

#### **🚨 Emergency Controls**
- **Manual Trading Halt**: Via API or configuration
- **Position Liquidation**: Emergency exit capabilities
- **Alert System**: Email/SMS notifications
- **Audit Trail**: Complete trade logging

---

## 📊 Monitoring & Control

### **Real-time Dashboard**
- **URL**: http://localhost:8501
- **Features**:
  - 📈 Live P&L tracking
  - 🛡️ Risk metrics monitoring
  - 🤖 Model performance analytics
  - 📋 Trade execution logs
  - ⚡ System health status

### **REST API Endpoints**
- **URL**: http://localhost:8000
- **Endpoints**:
  - `/status` - Complete system status
  - `/health` - Health check
  - `/risk-stats` - Risk management metrics
  - `/portfolio` - Current portfolio status
  - `/performance` - Performance analytics

### **Log Files**
```
logs/
├── trading_system_YYYYMMDD.log  # Main system logs
├── errors_YYYYMMDD.log          # Error logs
└── trades_YYYYMMDD.log          # Trade execution logs
```

### **Key Metrics to Monitor**
- **Win Rate**: Target 55-65%
- **Sharpe Ratio**: Target >1.5
- **Max Drawdown**: Keep <10%
- **Daily P&L**: Monitor against caps
- **System Latency**: Keep <100ms
- **Veto Rate**: Monitor risk manager activity

---

## 🔧 Advanced Configuration

### **Trading Universe Customization**
```python
# In config/trading_config.py
TRADING_UNIVERSE = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS",
    # Add your preferred stocks here
]
```

### **ML Model Parameters**
```python
# Auto-training settings
RETRAIN_INTERVAL_HOURS = 24        # Daily retraining
MIN_ACCURACY_THRESHOLD = 0.55      # 55% minimum accuracy
MIN_TRAINING_SAMPLES = 10000       # Minimum data points
```

### **Risk Management Tuning**
```python
# Fine-tune risk parameters
MAX_RISK_PER_TRADE = 0.005         # Adjust based on risk tolerance
DAILY_LOSS_CAP = 0.03              # Adjust based on capital
VOLATILITY_THRESHOLD = 0.05        # Market volatility limit
```

---

## 🆘 Troubleshooting

### **Common Issues & Solutions**

#### **"Failed to download historical data"**
- **Cause**: Internet connectivity or Yahoo Finance rate limiting
- **Solution**: Check internet connection, retry after few minutes

#### **"Upstox API authentication failed"**
- **Cause**: Invalid API keys or expired tokens
- **Solution**: Verify API keys in `.env` file, check Upstox account

#### **"Model accuracy below threshold"**
- **Cause**: Insufficient or poor quality data
- **Solution**: Let system download more data, check market conditions

#### **"All data sources failed"**
- **Cause**: Network issues or API rate limiting
- **Solution**: Check internet, wait for rate limit reset

### **Getting Help**
- **Logs**: Check `logs/` directory for detailed error information
- **Dashboard**: Monitor system status at http://localhost:8501
- **API**: Check system health at http://localhost:8000/health

---

## 🎯 Success Checklist

### **Paper Trading Validation**
- [ ] System starts without errors
- [ ] ML models train successfully (>55% accuracy)
- [ ] Data feeds working (Yahoo Finance)
- [ ] Risk manager vetoing unsafe trades
- [ ] Dashboard showing live data
- [ ] Positive paper trading returns

### **Live Trading Readiness**
- [ ] Upstox API keys configured and tested
- [ ] Paper trading performance validated
- [ ] Risk parameters conservative
- [ ] Monitoring systems active
- [ ] Emergency procedures tested
- [ ] Sufficient account balance

### **Ongoing Monitoring**
- [ ] Daily performance review
- [ ] Risk metrics within limits
- [ ] Model accuracy maintained
- [ ] System health green
- [ ] No excessive vetoing
- [ ] Drawdown within limits

---

**🚀 You're now ready to run the AI Trading System with full live trading capabilities!**

The system provides complete automation while maintaining strict risk controls and comprehensive monitoring. Start with paper trading to validate performance, then gradually scale to live trading with confidence.

---

*For additional support, monitor the system logs and dashboard for real-time status and performance metrics.*
