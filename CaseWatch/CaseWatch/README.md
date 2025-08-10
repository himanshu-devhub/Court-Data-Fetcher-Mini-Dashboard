# Delhi High Court Case Scraper

A Flask web application that scrapes case data from the Delhi High Court website and displays it in a user-friendly dashboard with PDF download functionality.

## Features

- **Case Search**: Search for cases by Case Type, Case Number, and Filing Year
- **Web Scraping**: Automated data extraction from Delhi High Court website using Playwright
- **CAPTCHA Handling**: Manual CAPTCHA solving interface for security compliance
- **PDF Downloads**: Direct download of court orders and judgments
- **Data Storage**: PostgreSQL database for query logging and case data caching
- **Responsive UI**: Bootstrap-based interface with dark theme support
- **Error Handling**: Comprehensive error handling with user-friendly messages

## Court Target

This application targets the **Delhi High Court** (https://delhihighcourt.nic.in/) for reliable data access. The scraper is specifically designed to work with their case search interface at https://delhihighcourt.nic.in/app/get-case-type-status.

## Technology Stack

### Backend
- **Flask**: Web framework
- **Playwright**: Browser automation for web scraping
- **BeautifulSoup**: HTML parsing
- **SQLAlchemy**: PostgreSQL ORM
- **PostgreSQL**: Database for storing query logs and case data

### Frontend
- **HTML5 & Bootstrap 5**: Responsive UI design
- **Vanilla JavaScript**: Client-side functionality
- **Font Awesome**: Icons

## Setup Instructions

### Prerequisites

1. Python 3.8 or higher
2. PostgreSQL database
3. Chrome/Chromium browser (for Playwright)

### Environment Variables

Create a `.env` file with the following variables:

```bash
# Database Configuration
DATABASE_URL=postgresql://username:password@localhost:5432/court_scraper

# Flask Configuration
SESSION_SECRET=your-secret-key-here
FLASK_ENV=development
FLASK_DEBUG=True

# Optional: PostgreSQL individual components (if not using DATABASE_URL)
PGHOST=localhost
PGPORT=5432
PGDATABASE=court_scraper
PGUSER=your_username
PGPASSWORD=your_password
