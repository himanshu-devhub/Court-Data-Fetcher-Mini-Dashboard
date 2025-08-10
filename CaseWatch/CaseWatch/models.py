from datetime import datetime
from app import db

class QueryLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    case_type = db.Column(db.String(100), nullable=False)
    case_number = db.Column(db.String(100), nullable=False)
    case_year = db.Column(db.Integer, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), nullable=False)  # 'success', 'failed', 'error'
    error_message = db.Column(db.Text)
    raw_response = db.Column(db.Text)
    parsed_data = db.Column(db.JSON)
    ip_address = db.Column(db.String(45))
    
    def __repr__(self):
        return f'<QueryLog {self.case_type}/{self.case_number}/{self.case_year}>'

class CaseData(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    case_type = db.Column(db.String(100), nullable=False)
    case_number = db.Column(db.String(100), nullable=False)
    case_year = db.Column(db.Integer, nullable=False)
    petitioner = db.Column(db.Text)
    respondent = db.Column(db.Text)
    filing_date = db.Column(db.Date)
    next_hearing_date = db.Column(db.Date)
    court_number = db.Column(db.String(50))
    status = db.Column(db.String(100))
    orders_links = db.Column(db.JSON)  # Store PDF links as JSON array
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Create unique constraint
    __table_args__ = (db.UniqueConstraint('case_type', 'case_number', 'case_year', name='unique_case'),)
    
    def __repr__(self):
        return f'<CaseData {self.case_type}/{self.case_number}/{self.case_year}>'
