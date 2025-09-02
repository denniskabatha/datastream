import requests
from bs4 import BeautifulSoup
import json
import re
from datetime import datetime
from app import app, db
from models import MarketData, ScrapeLog
from sqlalchemy import func
import logging

def scrape_yahoo_finance():
    """Scrape market data from Yahoo Finance using JSON data extraction"""
    try:
        # Popular stocks and forex pairs to scrape with their real names
        market_data = {
            # Major Stocks
            'AAPL': 'Apple Inc.',
            'GOOGL': 'Alphabet Inc.',
            'MSFT': 'Microsoft Corporation', 
            'AMZN': 'Amazon.com Inc.',
            'TSLA': 'Tesla Inc.',
            'NVDA': 'NVIDIA Corporation',
            'META': 'Meta Platforms Inc.',
            'NFLX': 'Netflix Inc.',
            'SPY': 'SPDR S&P 500 ETF Trust',
            'QQQ': 'Invesco QQQ Trust',
            
            # Major Forex Pairs (working symbols only)
            'EURUSD=X': 'EUR/USD'
        }
        scraped_count = 0
        
        for symbol, name in market_data.items():
            try:
                url = f"https://finance.yahoo.com/quote/{symbol}"
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                }
                
                response = requests.get(url, headers=headers, timeout=15)
                response.raise_for_status()
                
                # Extract JSON data from the page
                text = response.text
                
                # More robust JSON extraction patterns
                price_pattern = re.compile(r'"regularMarketPrice":\s*\{\s*"raw":\s*([0-9.]+)')
                change_pattern = re.compile(r'"regularMarketChange":\s*\{\s*"raw":\s*([+-]?[0-9.]+)')
                change_percent_pattern = re.compile(r'"regularMarketChangePercent":\s*\{\s*"raw":\s*([+-]?[0-9.]+)')
                volume_pattern = re.compile(r'"regularMarketVolume":\s*\{\s*"raw":\s*([0-9]+)')
                market_cap_pattern = re.compile(r'"marketCap":\s*\{\s*"raw":\s*([0-9]+)')
                
                # Extract data with better error handling
                price_match = price_pattern.search(text)
                price = float(price_match.group(1)) if price_match else 0.0
                
                change_match = change_pattern.search(text)
                change = float(change_match.group(1)) if change_match else 0.0
                
                change_percent_match = change_percent_pattern.search(text)
                change_percent = float(change_percent_match.group(1)) if change_percent_match else 0.0
                
                volume_match = volume_pattern.search(text)
                volume = int(volume_match.group(1)) if volume_match else 0
                
                market_cap_match = market_cap_pattern.search(text)
                market_cap = int(market_cap_match.group(1)) if market_cap_match else 0
                
                # Only save if we got valid price data
                if price > 0:
                    # Save to database
                    market_data_record = MarketData(
                        symbol=symbol,
                        name=name,
                        price=price,
                        change=change,
                        change_percent=change_percent,
                        volume=volume,
                        market_cap=market_cap
                    )
                    
                    db.session.add(market_data_record)
                    scraped_count += 1
                    logging.info(f"Successfully scraped {symbol}: ${price}")
                else:
                    logging.warning(f"No valid price data found for {symbol}")
                
            except Exception as e:
                logging.error(f"Error scraping {symbol}: {str(e)}")
                continue
        
        db.session.commit()
        
        # Log successful scrape
        log = ScrapeLog(
            source='Yahoo Finance',
            status='success',
            message=f'Successfully scraped {scraped_count} symbols',
            records_scraped=scraped_count
        )
        db.session.add(log)
        db.session.commit()
        
        logging.info(f"Successfully scraped {scraped_count} symbols from Yahoo Finance")
        
    except Exception as e:
        db.session.rollback()
        logging.error(f"Error in Yahoo Finance scraper: {str(e)}")
        
        # Log error
        log = ScrapeLog(
            source='Yahoo Finance',
            status='error',
            message=str(e),
            records_scraped=0
        )
        db.session.add(log)
        db.session.commit()

def scrape_market_data():
    """Main function to scrape market data from various sources"""
    with app.app_context():
        logging.info("Starting market data scraping...")
        scrape_yahoo_finance()
        logging.info("Market data scraping completed")

def get_latest_market_data():
    """Get the latest market data for each symbol"""
    with app.app_context():
        # Get the latest record for each symbol
        subquery = db.session.query(
            MarketData.symbol,
            func.max(MarketData.timestamp).label('max_timestamp')
        ).group_by(MarketData.symbol).subquery()
        
        latest_data = db.session.query(MarketData).join(
            subquery,
            (MarketData.symbol == subquery.c.symbol) & 
            (MarketData.timestamp == subquery.c.max_timestamp)
        ).all()
        
        return [data.to_dict() for data in latest_data]
