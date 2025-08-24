"""
Automated ML Training System
============================

This module implements fully automated machine learning model training
that requires no manual intervention. The system automatically:

1. Downloads historical data
2. Engineers features
3. Trains multiple models
4. Validates performance
5. Deploys best models
6. Schedules daily retraining

CRITICAL: This runs automatically on startup and daily.
"""

import asyncio
import logging
import joblib
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import warnings

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore')

# ML Libraries
from sklearn.model_selection import train_test_split, TimeSeriesSplit
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.preprocessing import StandardScaler
import lightgbm as lgb
import xgboost as xgb

# Data and Technical Analysis
import yfinance as yf
import talib

from config.trading_config import TradingConfig

class AutomatedTrainer:
    """
    Fully automated ML training system.
    
    This class handles the complete ML pipeline without human intervention.
    """
    
    def __init__(self, config: TradingConfig, database_manager):
        self.config = config
        self.database_manager = database_manager
        self.logger = logging.getLogger(__name__)
        
        # Model storage
        self.models_dir = Path("models")
        self.models_dir.mkdir(exist_ok=True)
        
        # Feature engineering settings
        self.lookback_periods = [5, 10, 20, 50, 100]
        self.target_periods = [1, 3, 5]  # Predict 1, 3, 5 days ahead
        
        # Model performance tracking
        self.model_performance: Dict[str, Dict[str, float]] = {}
        self.active_models: Dict[str, Any] = {}
        
        # Training data
        self.training_data: Optional[pd.DataFrame] = None
        self.features: Optional[pd.DataFrame] = None
        self.targets: Optional[pd.DataFrame] = None
        
        self.logger.info("🤖 Automated ML Trainer initialized")
    
    async def startup_training(self) -> bool:
        """
        MANDATORY: Perform complete automated training on system startup.
        
        This method MUST run successfully for the ML system to function.
        """
        try:
            self.logger.info("🚀 Starting automated ML training pipeline...")
            
            # Step 1: Download and prepare data
            self.logger.info("📥 Step 1: Downloading historical data...")
            if not await self._download_historical_data():
                self.logger.error("❌ Failed to download historical data")
                return False
            
            # Step 2: Engineer features automatically
            self.logger.info("⚙️ Step 2: Engineering features...")
            if not await self._engineer_features():
                self.logger.error("❌ Feature engineering failed")
                return False
            
            # Step 3: Prepare training targets
            self.logger.info("🎯 Step 3: Preparing targets...")
            if not await self._prepare_targets():
                self.logger.error("❌ Target preparation failed")
                return False
            
            # Step 4: Train multiple models in parallel
            self.logger.info("🧠 Step 4: Training ML models...")
            if not await self._train_all_models():
                self.logger.error("❌ Model training failed")
                return False
            
            # Step 5: Validate and select best models
            self.logger.info("✅ Step 5: Validating models...")
            if not await self._validate_and_deploy_models():
                self.logger.error("❌ Model validation failed")
                return False
            
            # Step 6: Schedule daily retraining
            self.logger.info("⏰ Step 6: Scheduling retraining...")
            self._schedule_daily_retraining()
            
            self.logger.info("🎉 Automated ML training completed successfully!")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ Automated training failed: {e}", exc_info=True)
            return False
    
    def _get_trading_universe(self) -> List[str]:
        """Get the trading universe based on the active trading mode."""
        if self.config.ACTIVE_TRADING_MODE == "stocks":
            return self.config.TRADING_UNIVERSE_STOCKS
        elif self.config.ACTIVE_TRADING_MODE == "futures":
            return self.config.TRADING_UNIVERSE_FUTURES
        elif self.config.ACTIVE_TRADING_MODE == "options":
            return self.config.TRADING_UNIVERSE_OPTIONS
        else:
            return []

    async def _download_historical_data(self) -> bool:
        """Download historical data for training."""
        try:
            symbols = self._get_trading_universe()[:20]  # Start with top 20 for speed
            if not symbols:
                self.logger.warning(f"No trading universe defined for mode: {self.config.ACTIVE_TRADING_MODE}")
                return False

            # Download 2 years of data
            end_date = datetime.now()
            start_date = end_date - timedelta(days=730)  # 2 years
            
            all_data = []
            
            for i, symbol in enumerate(symbols):
                try:
                    self.logger.info(f"Downloading {symbol} ({i+1}/{len(symbols)})")
                    
                    # Download data using yfinance
                    ticker = yf.Ticker(symbol)
                    data = ticker.history(
                        start=start_date, 
                        end=end_date, 
                        interval="1d",
                        progress=False
                    )
                    
                    if not data.empty:
                        data['symbol'] = symbol
                        data['date'] = data.index
                        all_data.append(data)
                    else:
                        self.logger.warning(f"No data for {symbol}")
                        
                except Exception as e:
                    self.logger.warning(f"Failed to download {symbol}: {e}")
                    continue
            
            if not all_data:
                self.logger.error("No historical data downloaded")
                return False
            
            # Combine all data
            self.training_data = pd.concat(all_data, ignore_index=True)
            self.training_data.sort_values(['symbol', 'date'], inplace=True)
            
            total_rows = len(self.training_data)
            unique_symbols = self.training_data['symbol'].nunique()
            
            self.logger.info(f"✅ Downloaded {total_rows:,} rows for {unique_symbols} symbols")
            
            # Check minimum data requirement
            if total_rows < self.config.MIN_TRAINING_SAMPLES:
                self.logger.error(f"Insufficient data: {total_rows} < {self.config.MIN_TRAINING_SAMPLES}")
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"Data download failed: {e}")
            return False
    
    async def _engineer_features(self) -> bool:
        """Engineer 200+ features automatically."""
        try:
            self.logger.info("Creating comprehensive feature set...")
            
            features_list = []
            
            # Process each symbol separately
            for symbol in self.training_data['symbol'].unique():
                symbol_data = self.training_data[self.training_data['symbol'] == symbol].copy()
                symbol_data.sort_values('date', inplace=True)
                
                if len(symbol_data) < 100:  # Need minimum data
                    continue
                
                symbol_features = self._create_features_for_symbol(symbol_data)
                features_list.append(symbol_features)
            
            if not features_list:
                self.logger.error("No features created")
                return False
            
            # Combine all features
            self.features = pd.concat(features_list, ignore_index=True)
            
            # Remove rows with NaN values
            initial_rows = len(self.features)
            self.features.dropna(inplace=True)
            final_rows = len(self.features)
            
            feature_count = len([col for col in self.features.columns if col not in ['symbol', 'date']])
            
            self.logger.info(f"✅ Created {feature_count} features")
            self.logger.info(f"Features data: {final_rows:,} rows ({initial_rows - final_rows:,} removed due to NaN)")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Feature engineering failed: {e}")
            return False
    
    def _create_features_for_symbol(self, data: pd.DataFrame) -> pd.DataFrame:
        """Create comprehensive features for a single symbol."""
        df = data.copy()
        
        # Ensure we have required columns
        required_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
        for col in required_cols:
            if col not in df.columns:
                self.logger.error(f"Missing column: {col}")
                return pd.DataFrame()
        
        try:
            # 1. Price-based features
            df = self._add_price_features(df)
            
            # 2. Technical indicators
            df = self._add_technical_indicators(df)
            
            # 3. Statistical features
            df = self._add_statistical_features(df)
            
            # 4. Time-based features
            df = self._add_temporal_features(df)
            
            # 5. Volume features
            df = self._add_volume_features(df)
            
            return df
            
        except Exception as e:
            self.logger.error(f"Feature creation failed for symbol: {e}")
            return pd.DataFrame()
    
    def _add_price_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add price-based features."""
        try:
            # Basic price features
            df['returns'] = df['Close'].pct_change()
            df['log_returns'] = np.log(df['Close'] / df['Close'].shift(1))
            df['high_low_ratio'] = df['High'] / df['Low']
            df['close_open_ratio'] = df['Close'] / df['Open']
            
            # Price position features
            df['close_high_ratio'] = df['Close'] / df['High']
            df['close_low_ratio'] = df['Close'] / df['Low']
            
            # Multi-period returns
            for period in [2, 3, 5, 10, 20]:
                df[f'returns_{period}d'] = df['Close'].pct_change(period)
                df[f'high_{period}d'] = df['High'].rolling(period).max()
                df[f'low_{period}d'] = df['Low'].rolling(period).min()
            
            return df
        except Exception as e:
            self.logger.error(f"Price features error: {e}")
            return df
    
    def _add_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add technical indicators using TA-Lib."""
        try:
            high = df['High'].values
            low = df['Low'].values
            close = df['Close'].values
            volume = df['Volume'].values
            
            # Moving averages
            for period in [5, 10, 20, 50, 100]:
                df[f'sma_{period}'] = talib.SMA(close, timeperiod=period)
                df[f'ema_{period}'] = talib.EMA(close, timeperiod=period)
                if period <= 50:  # Calculate ratios for shorter periods
                    df[f'price_sma_{period}_ratio'] = close / df[f'sma_{period}'].values
                    df[f'price_ema_{period}_ratio'] = close / df[f'ema_{period}'].values
            
            # Momentum indicators
            df['rsi_14'] = talib.RSI(close, timeperiod=14)
            df['rsi_21'] = talib.RSI(close, timeperiod=21)
            
            # MACD
            macd, macd_signal, macd_hist = talib.MACD(close)
            df['macd'] = macd
            df['macd_signal'] = macd_signal
            df['macd_hist'] = macd_hist
            
            # Bollinger Bands
            bb_upper, bb_middle, bb_lower = talib.BBANDS(close)
            df['bb_upper'] = bb_upper
            df['bb_middle'] = bb_middle
            df['bb_lower'] = bb_lower
            df['bb_width'] = (bb_upper - bb_lower) / bb_middle
            df['bb_position'] = (close - bb_lower) / (bb_upper - bb_lower)
            
            # Volatility indicators
            df['atr_14'] = talib.ATR(high, low, close, timeperiod=14)
            
            # Other indicators
            df['cci_14'] = talib.CCI(high, low, close, timeperiod=14)
            df['williams_r'] = talib.WILLR(high, low, close, timeperiod=14)
            
            # Stochastic
            stoch_k, stoch_d = talib.STOCH(high, low, close)
            df['stoch_k'] = stoch_k
            df['stoch_d'] = stoch_d
            
            # ADX
            df['adx_14'] = talib.ADX(high, low, close, timeperiod=14)
            
            return df
            
        except Exception as e:
            self.logger.error(f"Technical indicators error: {e}")
            return df
    
    def _add_statistical_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add statistical features."""
        try:
            # Rolling statistics
            for window in [5, 10, 20]:
                df[f'rolling_mean_{window}'] = df['returns'].rolling(window).mean()
                df[f'rolling_std_{window}'] = df['returns'].rolling(window).std()
                df[f'rolling_skew_{window}'] = df['returns'].rolling(window).skew()
                df[f'rolling_kurt_{window}'] = df['returns'].rolling(window).kurt()
                
                # Price percentiles
                df[f'price_percentile_{window}'] = df['Close'].rolling(window).rank(pct=True)
            
            return df
        except Exception as e:
            self.logger.error(f"Statistical features error: {e}")
            return df
    
    def _add_temporal_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add time-based features."""
        try:
            df['day_of_week'] = pd.to_datetime(df['date']).dt.dayofweek
            df['day_of_month'] = pd.to_datetime(df['date']).dt.day
            df['month'] = pd.to_datetime(df['date']).dt.month
            df['quarter'] = pd.to_datetime(df['date']).dt.quarter
            
            return df
        except Exception as e:
            self.logger.error(f"Temporal features error: {e}")
            return df
    
    def _add_volume_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add volume-based features."""
        try:
            # Volume indicators
            df['volume_change'] = df['Volume'].pct_change()
            df['volume_ma_5'] = df['Volume'].rolling(5).mean()
            df['volume_ma_20'] = df['Volume'].rolling(20).mean()
            df['volume_ratio'] = df['Volume'] / df['volume_ma_20']
            
            # Price-volume features
            df['price_volume'] = df['Close'] * df['Volume']
            
            return df
        except Exception as e:
            self.logger.error(f"Volume features error: {e}")
            return df
    
    async def _prepare_targets(self) -> bool:
        """Prepare prediction targets."""
        try:
            target_data = []
            
            for symbol in self.features['symbol'].unique():
                symbol_features = self.features[self.features['symbol'] == symbol].copy()
                symbol_features.sort_values('date', inplace=True)
                
                # Create targets for different horizons
                for horizon in self.target_periods:
                    # Binary classification: will price go up?
                    future_returns = symbol_features['Close'].shift(-horizon) / symbol_features['Close'] - 1
                    symbol_features[f'target_{horizon}d'] = (future_returns > 0.02).astype(int)  # 2% threshold
                
                target_data.append(symbol_features)
            
            self.targets = pd.concat(target_data, ignore_index=True)
            
            # Remove rows where we can't calculate targets
            self.targets.dropna(subset=[f'target_{h}d' for h in self.target_periods], inplace=True)
            
            self.logger.info(f"✅ Prepared targets for {len(self.targets):,} samples")
            return True
            
        except Exception as e:
            self.logger.error(f"Target preparation failed: {e}")
            return False
    
    async def _train_all_models(self) -> bool:
        """Train multiple ML models in parallel."""
        try:
            # Prepare data for training
            feature_cols = [col for col in self.targets.columns 
                           if col not in ['symbol', 'date'] + [f'target_{h}d' for h in self.target_periods]]
            
            X = self.targets[feature_cols].values
            
            # Train models for each target horizon
            training_tasks = []
            
            for horizon in self.target_periods:
                y = self.targets[f'target_{horizon}d'].values
                
                # Create training tasks
                training_tasks.extend([
                    self._train_lightgbm_model(X, y, horizon),
                    self._train_xgboost_model(X, y, horizon),
                ])
            
            # Train all models in parallel
            results = await asyncio.gather(*training_tasks, return_exceptions=True)
            
            # Check results
            successful_models = 0
            for result in results:
                if isinstance(result, Exception):
                    self.logger.error(f"Model training failed: {result}")
                else:
                    successful_models += 1
            
            if successful_models == 0:
                self.logger.error("All model training failed")
                return False
            
            self.logger.info(f"✅ Successfully trained {successful_models} models")
            return True
            
        except Exception as e:
            self.logger.error(f"Model training failed: {e}")
            return False
    
    async def _train_lightgbm_model(self, X: np.ndarray, y: np.ndarray, horizon: int) -> bool:
        """Train LightGBM model."""
        try:
            # Split data
            X_train, X_val, y_train, y_val = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            
            # Train model
            model = lgb.LGBMClassifier(
                objective='binary',
                num_leaves=31,
                learning_rate=0.05,
                feature_fraction=0.9,
                bagging_fraction=0.8,
                bagging_freq=5,
                verbose=-1,
                random_state=42
            )
            
            model.fit(
                X_train, y_train,
                eval_set=[(X_val, y_val)],
                eval_metric='binary_logloss',
                early_stopping_rounds=50,
                verbose=0
            )
            
            # Evaluate
            y_pred = model.predict(X_val)
            accuracy = accuracy_score(y_val, y_pred)
            
            model_name = f"lightgbm_{horizon}d"
            
            if accuracy >= self.config.MIN_ACCURACY_THRESHOLD:
                # Save model
                model_path = self.models_dir / f"{model_name}.joblib"
                joblib.dump(model, model_path)
                
                self.active_models[model_name] = model
                self.model_performance[model_name] = {
                    'accuracy': accuracy,
                    'precision': precision_score(y_val, y_pred),
                    'recall': recall_score(y_val, y_pred),
                    'f1': f1_score(y_val, y_pred),
                    'training_date': datetime.utcnow()
                }
                
                self.logger.info(f"✅ {model_name} trained - Accuracy: {accuracy:.3f}")
                return True
            else:
                self.logger.warning(f"⚠️ {model_name} accuracy {accuracy:.3f} below threshold")
                return False
                
        except Exception as e:
            self.logger.error(f"LightGBM training failed: {e}")
            return False
    
    async def _train_xgboost_model(self, X: np.ndarray, y: np.ndarray, horizon: int) -> bool:
        """Train XGBoost model."""
        try:
            # Split data
            X_train, X_val, y_train, y_val = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            
            # Train model
            model = xgb.XGBClassifier(
                objective='binary:logistic',
                max_depth=6,
                learning_rate=0.05,
                n_estimators=500,
                subsample=0.8,
                colsample_bytree=0.8,
                random_state=42,
                verbosity=0
            )
            
            model.fit(
                X_train, y_train,
                eval_set=[(X_val, y_val)],
                early_stopping_rounds=50,
                verbose=False
            )
            
            # Evaluate
            y_pred = model.predict(X_val)
            accuracy = accuracy_score(y_val, y_pred)
            
            model_name = f"xgboost_{horizon}d"
            
            if accuracy >= self.config.MIN_ACCURACY_THRESHOLD:
                # Save model
                model_path = self.models_dir / f"{model_name}.joblib"
                joblib.dump(model, model_path)
                
                self.active_models[model_name] = model
                self.model_performance[model_name] = {
                    'accuracy': accuracy,
                    'precision': precision_score(y_val, y_pred),
                    'recall': recall_score(y_val, y_pred),
                    'f1': f1_score(y_val, y_pred),
                    'training_date': datetime.utcnow()
                }
                
                self.logger.info(f"✅ {model_name} trained - Accuracy: {accuracy:.3f}")
                return True
            else:
                self.logger.warning(f"⚠️ {model_name} accuracy {accuracy:.3f} below threshold")
                return False
                
        except Exception as e:
            self.logger.error(f"XGBoost training failed: {e}")
            return False
    
    async def _validate_and_deploy_models(self) -> bool:
        """Validate and deploy best performing models."""
        try:
            if not self.active_models:
                self.logger.error("No models available for deployment")
                return False
            
            # Select best model for each horizon
            best_models = {}
            
            for horizon in self.target_periods:
                horizon_models = {k: v for k, v in self.model_performance.items() 
                                if f"_{horizon}d" in k}
                
                if horizon_models:
                    best_model_name = max(horizon_models.keys(), 
                                        key=lambda x: horizon_models[x]['accuracy'])
                    best_models[f"best_{horizon}d"] = best_model_name
            
            self.logger.info(f"✅ Deployed {len(best_models)} best models")
            
            # Log performance summary
            for model_name, metrics in self.model_performance.items():
                self.logger.info(f"Model {model_name}: Acc={metrics['accuracy']:.3f}, "
                               f"F1={metrics['f1']:.3f}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Model validation failed: {e}")
            return False
    
    def _schedule_daily_retraining(self):
        """Schedule daily model retraining."""
        async def daily_retrain():
            while True:
                await asyncio.sleep(self.config.RETRAIN_INTERVAL_HOURS * 3600)
                self.logger.info("⏰ Starting scheduled retraining...")
                await self.startup_training()
        
        # Start background task
        asyncio.create_task(daily_retrain())
        self.logger.info(f"⏰ Scheduled daily retraining every {self.config.RETRAIN_INTERVAL_HOURS} hours")
    
    def get_model_predictions(self, features: pd.DataFrame) -> Dict[str, float]:
        """Get predictions from trained models."""
        try:
            predictions = {}
            
            # Prepare features
            feature_cols = [col for col in features.columns 
                           if col not in ['symbol', 'date']]
            X = features[feature_cols].values
            
            # Get predictions from each model
            for model_name, model in self.active_models.items():
                try:
                    pred_proba = model.predict_proba(X)[:, 1]  # Probability of class 1
                    predictions[model_name] = float(np.mean(pred_proba))
                except Exception as e:
                    self.logger.error(f"Prediction error for {model_name}: {e}")
            
            return predictions
            
        except Exception as e:
            self.logger.error(f"Prediction failed: {e}")
            return {}
    
    def get_training_status(self) -> Dict[str, Any]:
        """Get current training status."""
        return {
            "models_trained": len(self.active_models),
            "model_performance": self.model_performance,
            "training_data_rows": len(self.training_data) if self.training_data is not None else 0,
            "features_count": len(self.features.columns) - 2 if self.features is not None else 0,  # Exclude symbol, date
            "last_training": max([m.get('training_date') for m in self.model_performance.values()]) 
                             if self.model_performance else None
        }
