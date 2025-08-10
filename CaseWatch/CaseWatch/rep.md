# Overview

A Flask web application that scrapes case data from the Delhi High Court website. The system allows users to search for legal cases by case type, number, and filing year, automatically extracting case information including party details, court orders, and PDF documents. Features include CAPTCHA handling, data caching, query logging, and a responsive dashboard interface.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Backend Architecture
- **Flask Framework**: Python web framework serving as the main application server
- **SQLAlchemy ORM**: Database abstraction layer for PostgreSQL integration
- **Modular Design**: Separated concerns with distinct modules:
  - `app.py`: Application factory and configuration
  - `routes.py`: HTTP request handling and business logic
  - `models.py`: Database schema definitions
  - `scraper.py`: Web scraping functionality

## Web Scraping Engine
- **Playwright**: Browser automation for JavaScript-heavy court website interaction
- **BeautifulSoup**: HTML parsing for data extraction
- **Asynchronous Processing**: Async/await pattern for efficient scraping operations
- **CAPTCHA Integration**: Manual CAPTCHA solving workflow with image encoding
- **Error Handling**: Comprehensive exception management for scraping failures

## Data Storage Strategy
- **PostgreSQL Database**: Primary data store with two main entities:
  - `QueryLog`: Audit trail of all search requests and responses
  - `CaseData`: Cached case information with unique constraints
- **JSON Storage**: Complex data structures (PDF links, parsed responses) stored as JSON columns
- **Connection Pool**: Database connection optimization with pool recycling

## Frontend Architecture
- **Server-Side Rendering**: Flask templates with Jinja2 templating engine
- **Bootstrap 5**: Responsive UI framework with dark theme support
- **Vanilla JavaScript**: Client-side form validation and user interactions
- **Progressive Enhancement**: Base functionality works without JavaScript

## Authentication & Security
- **Session Management**: Flask sessions for state management during multi-step processes
- **CAPTCHA Compliance**: Respects court website security measures
- **Input Validation**: Server and client-side validation for case parameters
- **Proxy-Ready**: ProxyFix middleware for deployment behind reverse proxies

## Error Handling & Logging
- **Structured Logging**: Python logging module with debug-level output
- **Flash Messages**: User-friendly error communication
- **Database Logging**: All queries and results stored for debugging
- **Graceful Degradation**: Fallback behaviors for scraping failures

# External Dependencies

## Third-Party Services
- **Delhi High Court Website**: Target scraping endpoint at delhihighcourt.nic.in
- **Case Search API**: Specific endpoint at `/app/get-case-type-status`

## Browser Automation
- **Playwright**: Chromium browser control for JavaScript rendering
- **Chrome/Chromium**: Required browser engine for headless operation

## Database
- **PostgreSQL**: Relational database for data persistence
- **Database URL**: Configurable via environment variable `DATABASE_URL`

## Frontend Libraries
- **Bootstrap 5 CDN**: UI framework loaded from Replit CDN with agent dark theme
- **Font Awesome 6.4.0**: Icon library from CloudFlare CDN
- **Bootstrap Tooltips**: JavaScript components for enhanced UX

## Python Packages
- **Flask**: Web framework and extensions (SQLAlchemy)
- **Playwright**: Browser automation
- **BeautifulSoup4**: HTML parsing
- **Requests**: HTTP client for additional web requests
- **SQLAlchemy**: Database ORM

## Configuration Management
- **Environment Variables**: 
  - `DATABASE_URL`: PostgreSQL connection string
  - `SESSION_SECRET`: Flask session encryption key
- **Default Fallbacks**: Development-friendly defaults for local testing