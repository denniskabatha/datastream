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
    """Scrape market data from Yahoo Finance"""
    try:
        # Popular stocks to scrape
        symbols = ['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'TSLA', 'NVDA', 'META', 'NFLX', 'SPY', 'QQQ']
        scraped_count = 0
        
        for symbol in symbols:
            try:
                url = f"https://finance.yahoo.com/quote/{symbol}"
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                }
                
                response = requests.get(url, headers=headers, timeout=10)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Extract data using various selectors
                price_elem = soup.find('fin-streamer', {'data-field': 'regularMarketPrice'})
                if not price_elem:
                    price_elem = soup.find('span', class_=re.compile(r'Fw\(b\).*Fz\(36px\)'))
                
                change_elem = soup.find('fin-streamer', {'data-field': 'regularMarketChange'})
                change_percent_elem = soup.find('fin-streamer', {'data-field': 'regularMarketChangePercent'})
                
                # Try alternative selectors if primary ones fail
                if not price_elem:
                    price_pattern = re.compile(r'"regularMarketPrice":\{"raw":([0-9.]+)')
                    price_match = price_pattern.search(response.text)
                    price = float(price_match.group(1)) if price_match else 0
                else:
                    price = float(price_elem.get_text().replace(',', ''))
                
                if change_elem:
                    change = float(change_elem.get_text().replace('+', '').replace(',', ''))
                else:
                    change_pattern = re.compile(r'"regularMarketChange":\{"raw":([+-]?[0-9.]+)')
                    change_match = change_pattern.search(response.text)
                    change = float(change_match.group(1)) if change_match else 0
                
                if change_percent_elem:
                    change_percent_text = change_percent_elem.get_text().replace('(', '').replace(')', '').replace('%', '').replace('+', '')
                    change_percent = float(change_percent_text)
                else:
                    change_percent_pattern = re.compile(r'"regularMarketChangePercent":\{"raw":([+-]?[0-9.]+)')
                    change_percent_match = change_percent_pattern.search(response.text)
                    change_percent = float(change_percent_match.group(1)) if change_percent_match else 0
                
                # Extract volume
                volume_pattern = re.compile(r'"regularMarketVolume":\{"raw":([0-9]+)')
                volume_match = volume_pattern.search(response.text)
                volume = int(volume_match.group(1)) if volume_match else 0
                
                # Extract market cap
                market_cap_pattern = re.compile(r'"marketCap":\{"raw":([0-9]+)')
                market_cap_match = market_cap_pattern.search(response.text)
                market_cap = int(market_cap_match.group(1)) if market_cap_match else 0
                
                # Get company name
                name_elem = soup.find('h1', {'data-reactid': True})
                if not name_elem:
                    name_elem = soup.find('h1')
                name = name_elem.get_text().split('(')[0].strip() if name_elem else symbol
                
                # Save to database
                market_data = MarketData(
                    symbol=symbol,
                    name=name,
                    price=price,
                    change=change,
                    change_percent=change_percent,
                    volume=volume,
                    market_cap=market_cap
                )
                
                db.session.add(market_data)
                scraped_count += 1
                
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
