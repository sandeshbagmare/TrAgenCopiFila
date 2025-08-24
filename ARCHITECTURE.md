
# AI Trading System - Architecture

This document outlines the architecture of the AI Trading System, a multi-agent algorithmic trading platform.

## System Architecture Diagram

```mermaid
graph TD
    A[Data Sources] --> B(Data Agent);
    B --> C{Data Store};
    C --> D(Technical Agent);
    C --> E(ML Agent);
    D --> F(Supervisor Agent);
    E --> F;
    G[Realm AI] --> F;
    H[Gemini AI] --> F;
    F --> I(Risk Manager);
    I --> J(Execution Engine);
    J --> K[Broker API];
    L(Dashboard) --> F;
    L --> I;
    L --> J;
```

## Flowchart

```mermaid
graph TD
    subgraph Data Ingestion
        A[Market Data] --> B{Data Agent};
        B --> C[Store in Database];
    end

    subgraph Signal Generation
        C --> D{Technical Agent};
        D --> E[Generate Technical Signals];
        C --> F{ML Agent};
        F --> G[Generate ML Predictions];
        H[Realm AI] --> I{Supervisor Agent};
        J[Gemini AI] --> I;
        E --> I;
        G --> I;
    end

    subgraph Decision & Execution
        I --> K{Aggregate Signals};
        K --> L[Apply Risk Management];
        L --> M{Execute Trade};
        M --> N[Broker];
    end

    subgraph Monitoring
        O[Dashboard] --> P{System Status};
        O --> Q{Performance Metrics};
        O --> R{Trade Logs};
    end
```

## Component Descriptions

*   **Data Sources:** External sources of market data, such as Yahoo Finance, Upstox, and other financial data providers.
*   **Data Agent:** Responsible for ingesting, cleaning, and storing market data from various sources.
*   **Data Store:** A database (e.g., PostgreSQL) and a cache (e.g., Redis) for storing market data, trading signals, and other system state.
*   **Technical Agent:** Generates trading signals based on classical technical analysis indicators.
*   **ML Agent:** Uses machine learning models to generate trading predictions.
*   **Realm AI:** An external AI service that provides advanced trading strategies.
*   **Gemini AI:** An external AI service that provides market insights and sentiment analysis.
*   **Supervisor Agent:** Aggregates signals from all agents and makes the final trading decisions.
*   **Risk Manager:** Evaluates trade proposals from the Supervisor Agent and has veto power over all trades.
*   **Execution Engine:** Places orders with the broker and manages the trade lifecycle.
*   **Broker API:** The API of the brokerage platform (e.g., Upstox) used for executing trades.
*   **Dashboard:** A web-based interface for monitoring the system, viewing performance metrics, and configuring trading parameters.
