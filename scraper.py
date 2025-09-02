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
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.5',
                    'Accept-Encoding': 'gzip, deflate',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1'
                }
                
                # Add retry mechanism for better reliability
                max_retries = 3
                for attempt in range(max_retries):
                    try:
                        response = requests.get(url, headers=headers, timeout=20)
                        response.raise_for_status()
                        break
                    except requests.RequestException as e:
                        if attempt == max_retries - 1:
                            raise e
                        logging.warning(f"Attempt {attempt + 1} failed for {symbol}, retrying...")
                        continue
                
                # Extract JSON data from the page
                text = response.text
                
                # Enhanced extraction patterns with multiple fallbacks
                patterns = {
                    'price': [
                        r'"regularMarketPrice":\s*\{\s*"raw":\s*([0-9.]+)',
                        r'"price":\s*([0-9.]+)',
                        r'data-symbol="' + re.escape(symbol) + r'"[^>]*data-field="regularMarketPrice"[^>]*>([0-9,.]+)',
                        r'regularMarketPrice.*?([0-9.]+)'
                    ],
                    'change': [
                        r'"regularMarketChange":\s*\{\s*"raw":\s*([+-]?[0-9.]+)',
                        r'"change":\s*([+-]?[0-9.]+)',
                        r'data-field="regularMarketChange"[^>]*>([+-]?[0-9,.]+)'
                    ],
                    'change_percent': [
                        r'"regularMarketChangePercent":\s*\{\s*"raw":\s*([+-]?[0-9.]+)',
                        r'"changePercent":\s*([+-]?[0-9.]+)',
                        r'data-field="regularMarketChangePercent"[^>]*>([+-]?[0-9,.%]+)'
                    ],
                    'volume': [
                        r'"regularMarketVolume":\s*\{\s*"raw":\s*([0-9,]+)',
                        r'"volume":\s*([0-9,]+)',
                        r'"avgTotalVolume":\s*\{\s*"raw":\s*([0-9,]+)',
                        r'Volume[^0-9]*([0-9,]+)'
                    ],
                    'market_cap': [
                        r'"marketCap":\s*\{\s*"raw":\s*([0-9,]+)',
                        r'"marketCap":\s*([0-9,]+)',
                        r'Market Cap[^0-9]*([0-9,.]+[BMK]?)',
                        r'"enterpriseValue":\s*\{\s*"raw":\s*([0-9,]+)'
                    ]
                }
                
                def extract_value(patterns_list, default=0.0, is_int=False):
                    """Extract value using multiple pattern attempts"""
                    for pattern in patterns_list:
                        try:
                            match = re.search(pattern, text, re.IGNORECASE)
                            if match:
                                value_str = match.group(1).replace(',', '').replace('%', '').replace('+', '')
                                
                                # Handle market cap suffixes (B, M, K)
                                if 'market_cap' in str(patterns_list) and value_str:
                                    if value_str.endswith('B'):
                                        return int(float(value_str[:-1]) * 1e9)
                                    elif value_str.endswith('M'):
                                        return int(float(value_str[:-1]) * 1e6)
                                    elif value_str.endswith('K'):
                                        return int(float(value_str[:-1]) * 1e3)
                                
                                if is_int:
                                    return int(float(value_str))
                                else:
                                    return float(value_str)
                        except (ValueError, AttributeError):
                            continue
                    return default
                
                # Extract data using enhanced patterns with fallbacks
                price = extract_value(patterns['price'])
                change = extract_value(patterns['change'])
                change_percent = extract_value(patterns['change_percent'])
                volume = extract_value(patterns['volume'], is_int=True)
                market_cap = extract_value(patterns['market_cap'], is_int=True)
                
                # Validate and clean data before saving
                if price > 0 and price < 1000000:  # Reasonable price range check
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
                    logging.info(f"Successfully scraped {symbol}: ${price} (Volume: {volume:,}, Market Cap: ${market_cap:,})")
                else:
                    logging.warning(f"Invalid price data for {symbol}: ${price}")
                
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
