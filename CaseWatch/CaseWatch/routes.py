import asyncio
from datetime import datetime
from flask import render_template, request, jsonify, redirect, url_for, flash, make_response, send_file
from app import app, db
from models import QueryLog, CaseData
from scraper import scraper
import logging

logger = logging.getLogger(__name__)

@app.route('/')
def index():
    """
    Main page with case search form
    """
    # Get case types from Delhi High Court (common types)
    case_types = [
        'W.P.(C)', 'CRL.A.', 'BAIL APPLN.', 'CRL.M.C.', 'CRL.REV.P.',
        'FAO', 'RFA', 'CS(OS)', 'C.A.', 'CONT.CAS(C)', 'MAT.APP.',
        'EX.P.', 'ARB.P.', 'CO.APP.', 'CRL.O.', 'OMP'
    ]
    
    # Get years (current year back to 1950)
    current_year = datetime.now().year
    years = list(range(current_year, 1949, -1))
    
    # Get recent queries for display
    recent_queries = QueryLog.query.order_by(QueryLog.timestamp.desc()).limit(10).all()
    
    return render_template('index.html', 
                         case_types=case_types, 
                         years=years,
                         recent_queries=recent_queries)

@app.route('/search', methods=['POST'])
def search_case():
    """
    Handle case search requests
    """
    try:
        case_type = request.form.get('case_type')
        case_number = request.form.get('case_number')
        case_year = request.form.get('case_year')
        captcha_solution = request.form.get('captcha_solution')
        
        # Validate input
        if not all([case_type, case_number, case_year]):
            flash('All fields are required', 'error')
            return redirect(url_for('index'))
        
        # Check if we have cached data
        cached_case = CaseData.query.filter_by(
            case_type=case_type,
            case_number=case_number,
            case_year=int(case_year)
        ).first()
        
        # Use cached data if it's less than 1 hour old
        if cached_case and (datetime.utcnow() - cached_case.last_updated).seconds < 3600:
            return render_template('results.html', 
                                 case_data=[cached_case],
                                 search_params={
                                     'case_type': case_type,
                                     'case_number': case_number,
                                     'case_year': case_year
                                 })
        
        # Create query log entry
        query_log = QueryLog(
            case_type=case_type,
            case_number=case_number,
            case_year=int(case_year),
            ip_address=request.environ.get('HTTP_X_REAL_IP', request.remote_addr),
            status='pending'
        )
        db.session.add(query_log)
        db.session.commit()
        
        # Perform scraping
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(
            scraper.scrape_case_data(case_type, case_number, case_year, captcha_solution)
        )
        loop.close()
        
        # Update query log
        query_log.status = result['status']
        
        if result['status'] == 'captcha_required':
            # Store CAPTCHA data in session and show CAPTCHA form
            query_log.error_message = 'CAPTCHA required'
            db.session.commit()
            
            return render_template('index.html', 
                                 case_types=[case_type],
                                 years=list(range(datetime.now().year, 1949, -1)),
                                 captcha_data=result['captcha_image'],
                                 search_params={
                                     'case_type': case_type,
                                     'case_number': case_number,
                                     'case_year': case_year
                                 })
        
        elif result['status'] == 'success':
            # Save successful result
            query_log.parsed_data = result['data']
            query_log.raw_response = result.get('raw_html', '')
            
            # Save or update case data
            for case_info in result['data']:
                case_data = CaseData.query.filter_by(
                    case_type=case_type,
                    case_number=case_number,
                    case_year=int(case_year)
                ).first()
                
                if not case_data:
                    case_data = CaseData(
                        case_type=case_type,
                        case_number=case_number,
                        case_year=int(case_year)
                    )
                
                # Update case data
                case_data.petitioner = case_info.get('petitioner', '')
                case_data.respondent = case_info.get('respondent', '')
                case_data.next_hearing_date = case_info.get('next_hearing_date')
                case_data.court_number = case_info.get('court_number')
                case_data.status = case_info.get('status', 'Active')
                case_data.orders_links = case_info.get('pdf_links', [])
                case_data.last_updated = datetime.utcnow()
                
                db.session.add(case_data)
            
            db.session.commit()
            
            return render_template('results.html', 
                                 case_data=result['data'],
                                 search_params={
                                     'case_type': case_type,
                                     'case_number': case_number,
                                     'case_year': case_year
                                 })
        
        else:
            # Handle errors
            query_log.error_message = result.get('message', 'Unknown error')
            db.session.commit()
            
            flash(result.get('message', 'Failed to fetch case data'), 'error')
            return redirect(url_for('index'))
    
    except Exception as e:
        logger.error(f"Search error: {str(e)}")
        flash(f'An error occurred: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/download_pdf')
def download_pdf():
    """
    Download PDF from court website
    """
    try:
        pdf_url = request.args.get('url')
        filename = request.args.get('filename', 'court_document.pdf')
        
        if not pdf_url:
            flash('PDF URL is required', 'error')
            return redirect(url_for('index'))
        
        # Download PDF asynchronously
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(scraper.download_pdf(pdf_url))
        loop.close()
        
        if result['status'] == 'success':
            response = make_response(result['content'])
            response.headers['Content-Type'] = result['content_type']
            response.headers['Content-Disposition'] = f'attachment; filename="{filename}"'
            return response
        else:
            flash(result.get('message', 'Failed to download PDF'), 'error')
            return redirect(url_for('index'))
    
    except Exception as e:
        logger.error(f"PDF download error: {str(e)}")
        flash(f'Download failed: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.route('/api/case_types')
def get_case_types():
    """
    API endpoint to get available case types
    """
    case_types = [
        'W.P.(C)', 'CRL.A.', 'BAIL APPLN.', 'CRL.M.C.', 'CRL.REV.P.',
        'FAO', 'RFA', 'CS(OS)', 'C.A.', 'CONT.CAS(C)', 'MAT.APP.',
        'EX.P.', 'ARB.P.', 'CO.APP.', 'CRL.O.', 'OMP', 'CRL.L.P.',
        'CONT.APP.(C)', 'CRL.REF.', 'C.R.P.', 'MAT.REF.', 'I.A.'
    ]
    return jsonify(case_types)

@app.route('/stats')
def stats():
    """
    Display scraping statistics
    """
    try:
        total_queries = QueryLog.query.count()
        successful_queries = QueryLog.query.filter_by(status='success').count()
        failed_queries = QueryLog.query.filter_by(status='error').count()
        captcha_queries = QueryLog.query.filter_by(status='captcha_required').count()
        
        total_cases = CaseData.query.count()
        
        recent_queries = QueryLog.query.order_by(QueryLog.timestamp.desc()).limit(50).all()
        
        stats_data = {
            'total_queries': total_queries,
            'successful_queries': successful_queries,
            'failed_queries': failed_queries,
            'captcha_queries': captcha_queries,
            'success_rate': round((successful_queries / total_queries * 100) if total_queries > 0 else 0, 2),
            'total_cases': total_cases,
            'recent_queries': recent_queries
        }
        
        return render_template('stats.html', stats=stats_data)
    
    except Exception as e:
        logger.error(f"Stats error: {str(e)}")
        flash(f'Failed to load statistics: {str(e)}', 'error')
        return redirect(url_for('index'))

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500
