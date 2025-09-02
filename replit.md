# Overview

This is a real-time market data dashboard application built with Flask that scrapes financial data from Yahoo Finance and displays it in a futuristic cyberpunk-themed web interface. The application provides live market data for popular stocks (AAPL, GOOGL, MSFT, etc.) with automated data collection, historical tracking, and interactive visualizations.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Backend Architecture
- **Framework**: Flask web application with SQLAlchemy ORM
- **Database**: SQLite for development with PostgreSQL support via environment variables
- **Scheduler**: APScheduler with BackgroundScheduler for automated data collection every 5 minutes
- **Models**: Two main entities - MarketData for stock information and ScrapeLog for tracking scrape operations
- **Routing**: RESTful API endpoints with JSON responses for market data and historical data

## Frontend Architecture
- **UI Framework**: Bootstrap 5 with custom cyberpunk CSS theming
- **JavaScript**: Vanilla JS with Chart.js for data visualization
- **Theme**: Futuristic cyberpunk design with animated background grid, neon colors, and glowing effects
- **Real-time Updates**: Client-side polling every 30 seconds for live data refresh
- **Responsive Design**: Mobile-first approach with Bootstrap grid system

## Data Collection System
- **Web Scraping**: BeautifulSoup-based scraper targeting Yahoo Finance
- **Data Sources**: Yahoo Finance quote pages for stock symbols
- **Error Handling**: Comprehensive logging and fallback mechanisms
- **Rate Limiting**: 5-minute intervals to avoid overwhelming data sources
- **Data Validation**: Multiple selector strategies for robust data extraction

## Database Schema
- **MarketData**: Stores symbol, name, price, change, volume, market cap with timestamps
- **ScrapeLog**: Tracks scraping operations with status, source, and error logging
- **Connection Pooling**: Configured with pool recycling and pre-ping for reliability

## Security and Configuration
- **Environment Variables**: Database URL and session secrets configurable via environment
- **Proxy Support**: ProxyFix middleware for deployment behind reverse proxies
- **Session Management**: Flask sessions with configurable secret keys
- **Request Headers**: User-agent spoofing for web scraping compliance

# External Dependencies

## Core Framework Dependencies
- **Flask**: Web framework with SQLAlchemy integration
- **SQLAlchemy**: ORM with DeclarativeBase for database operations
- **APScheduler**: Background task scheduling for automated data collection

## Web Scraping Stack
- **Requests**: HTTP client for fetching web pages
- **BeautifulSoup4**: HTML parsing and data extraction
- **User-Agent Headers**: Browser simulation for Yahoo Finance access

## Frontend Libraries
- **Bootstrap 5**: CSS framework for responsive design
- **Font Awesome**: Icon library for UI elements
- **Chart.js**: JavaScript charting library for data visualization

## Development Tools
- **Werkzeug**: WSGI utilities including ProxyFix middleware
- **Python Logging**: Built-in logging for debugging and monitoring

## Data Sources
- **Yahoo Finance**: Primary source for real-time stock market data
- **Stock Symbols**: AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, NFLX, SPY, QQQ