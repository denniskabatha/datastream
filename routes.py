from flask import render_template, jsonify, request
from app import app, db
from models import MarketData, ScrapeLog
from scraper import get_latest_market_data, scrape_market_data
from sqlalchemy import func, desc
from datetime import datetime, timedelta
import csv
import io
from flask import make_response

@app.route('/')
def dashboard():
    """Main dashboard route"""
    return render_template('dashboard.html')

@app.route('/api/market-data')
def api_market_data():
    """API endpoint to get latest market data"""
    try:
        data = get_latest_market_data()
        return jsonify({
            'success': True,
            'data': data,
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/historical-data/<symbol>')
def api_historical_data(symbol):
    """API endpoint to get historical data for a specific symbol"""
    try:
        # Get data from the last 24 hours
        since = datetime.utcnow() - timedelta(hours=24)
        
        historical_data = db.session.query(MarketData).filter(
            MarketData.symbol == symbol.upper(),
            MarketData.timestamp >= since
        ).order_by(MarketData.timestamp.asc()).all()
        
        data = [record.to_dict() for record in historical_data]
        
        return jsonify({
            'success': True,
            'data': data,
            'symbol': symbol.upper()
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/scrape-now')
def api_scrape_now():
    """API endpoint to trigger immediate scraping"""
    try:
        scrape_market_data()
        return jsonify({
            'success': True,
            'message': 'Market data scraping initiated'
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/scrape-logs')
def api_scrape_logs():
    """API endpoint to get scraping logs"""
    try:
        logs = db.session.query(ScrapeLog).order_by(desc(ScrapeLog.timestamp)).limit(10).all()
        
        log_data = [{
            'id': log.id,
            'source': log.source,
            'status': log.status,
            'message': log.message,
            'records_scraped': log.records_scraped,
            'timestamp': log.timestamp.isoformat()
        } for log in logs]
        
        return jsonify({
            'success': True,
            'data': log_data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/export/csv')
def export_csv():
    """Export latest market data as CSV"""
    try:
        data = get_latest_market_data()
        
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow(['Symbol', 'Name', 'Price', 'Change', 'Change %', 'Volume', 'Market Cap', 'Timestamp'])
        
        # Write data
        for record in data:
            writer.writerow([
                record['symbol'],
                record['name'],
                record['price'],
                record['change'],
                record['change_percent'],
                record['volume'],
                record['market_cap'],
                record['timestamp']
            ])
        
        response = make_response(output.getvalue())
        response.headers['Content-Type'] = 'text/csv'
        response.headers['Content-Disposition'] = f'attachment; filename=market_data_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        
        return response
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
