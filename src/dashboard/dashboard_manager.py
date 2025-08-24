"""
Dashboard Manager - Streamlit Dashboard
======================================

Simple dashboard for monitoring the trading system.
"""

import asyncio
import logging
import subprocess
import sys
from pathlib import Path

from config.trading_config import TradingConfig

class DashboardManager:
    """Manages the Streamlit dashboard."""
    
    def __init__(self, config: TradingConfig, database_manager, performance_monitor):
        self.config = config
        self.database_manager = database_manager
        self.performance_monitor = performance_monitor
        self.logger = logging.getLogger(__name__)
        
        self.dashboard_process = None
    
    async def start(self):
        """Start the dashboard."""
        try:
            # Create a simple dashboard file
            await self._create_dashboard_file()
            
            # Start Streamlit
            dashboard_path = Path("dashboard") / "main_dashboard.py"
            
            cmd = [
                sys.executable, "-m", "streamlit", "run", 
                str(dashboard_path),
                "--server.port", str(self.config.DASHBOARD_PORT),
                "--server.headless", "true",
                "--logger.level", "error"
            ]
            
            self.dashboard_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            
            self.logger.info(f"📊 Dashboard started on port {self.config.DASHBOARD_PORT}")
            
        except Exception as e:
            self.logger.error(f"Dashboard startup failed: {e}")
    
    async def _create_dashboard_file(self):
        """Create a simple dashboard file."""
        dashboard_dir = Path("dashboard")
        dashboard_dir.mkdir(exist_ok=True)
        
        dashboard_content = '''
import streamlit as st
import pandas as pd
import time
from datetime import datetime
import plotly.graph_objects as go

st.set_page_config(page_title="AI Trading System", layout="wide")

st.title("🤖 AI Trading System Dashboard")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("System Status", "Running", "✅")

with col2:
    st.metric("Trading Mode", st.session_state.get('active_trading_mode', 'stocks').capitalize(), "📄")

with col3:
    st.metric("Uptime", "00:05:23", "⏱️")

st.header("📊 System Overview")

# Create some demo data
data = {
    "Component": ["Data Agent", "Risk Manager", "ML Agent", "Technical Agent", "Execution Engine"],
    "Status": ["Active", "Active", "Active", "Active", "Active"],
    "Last Update": [datetime.now().strftime("%H:%M:%S")] * 5
}

df = pd.DataFrame(data)
st.dataframe(df, use_container_width=True)

st.header("📈 Performance Metrics")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Risk Statistics")
    st.write("• Total Evaluations: 0")
    st.write("• Vetoed Trades: 0")
    st.write("• Veto Rate: 0%")

with col2:
    st.subheader("Portfolio Status")
    st.write("• Cash: ₹10,00,000")
    st.write("• Positions: 0")
    st.write("• Total Value: ₹10,00,000")

st.header("💹 Live Market Chart")
# Create a dummy chart
chart_data = pd.DataFrame(
    {
        "time": pd.to_datetime(["2023-01-01 09:15", "2023-01-01 09:16", "2023-01-01 09:17", "2023-01-01 09:18"]),
        "price": [100, 101, 100.5, 102]
    }
)
fig = go.Figure(data=go.Scatter(x=chart_data["time"], y=chart_data["price"], mode='lines'))
st.plotly_chart(fig, use_container_width=True)

st.header("⚙️ System Configuration")
active_trading_mode = st.selectbox(
    "Active Trading Mode",
    options=["stocks", "futures", "options", "intraday"],
    index=0,
    key='active_trading_mode'
)

st.header("💡 Trading Strategies")
st.write("**Momentum Strategy:** Buys assets that have shown an upward trend in price over a recent period.")
st.write("**Mean Reversion Strategy:** Assumes that asset prices will tend to revert to their historical average.")
st.write("**Arbitrage Strategy:** Exploits price differences of the same asset on different markets.")


st.header("📋 Recent Activity")
st.write("No recent activity to display.")

# Auto-refresh
time.sleep(5)
st.rerun()
'''
        
        with open(dashboard_dir / "main_dashboard.py", "w") as f:
            f.write(dashboard_content)
    
    async def shutdown(self):
        """Shutdown dashboard."""
        try:
            if self.dashboard_process:
                self.dashboard_process.terminate()
                self.dashboard_process.wait()
            
            self.logger.info("Dashboard shutdown complete")
            
        except Exception as e:
            self.logger.error(f"Dashboard shutdown error: {e}")
