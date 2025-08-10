import asyncio
import logging
import re
from datetime import datetime
from urllib.parse import urljoin
import base64
from io import BytesIO
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
import requests
from models import QueryLog, CaseData
from app import db

logger = logging.getLogger(__name__)

class DelhiHighCourtScraper:
    def __init__(self):
        self.base_url = "https://delhihighcourt.nic.in"
        self.search_url = "https://delhihighcourt.nic.in/app/get-case-type-status"
        
    async def scrape_case_data(self, case_type, case_number, case_year, captcha_solution=None):
        """
        Scrape case data from Delhi High Court website
        """
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                
                # Navigate to the search page
                await page.goto(self.search_url)
                await page.wait_for_load_state('networkidle')
                
                # Fill form fields
                await page.select_option('select:has-text("Select")', case_type)
                await page.fill('input[placeholder*="Case Number"]', case_number)
                await page.select_option('select:has-text("Select")', str(case_year))
                
                # Get CAPTCHA image
                captcha_data = await self.get_captcha_image(page)
                
                if not captcha_solution and captcha_data:
                    await browser.close()
                    return {
                        'status': 'captcha_required',
                        'captcha_image': captcha_data,
                        'message': 'CAPTCHA solution required'
                    }
                
                # Enter CAPTCHA solution
                if captcha_solution:
                    await page.fill('input[placeholder*="Enter Captcha"]', captcha_solution)
                
                # Submit form
                await page.click('button:has-text("Submit")')
                await page.wait_for_load_state('networkidle')
                
                # Check for errors
                error_message = await self.check_for_errors(page)
                if error_message:
                    await browser.close()
                    return {
                        'status': 'error',
                        'message': error_message
                    }
                
                # Parse results
                html_content = await page.content()
                parsed_data = await self.parse_case_results(html_content)
                
                await browser.close()
                
                if parsed_data:
                    return {
                        'status': 'success',
                        'data': parsed_data,
                        'raw_html': html_content
                    }
                else:
                    return {
                        'status': 'no_data',
                        'message': 'No case data found for the given parameters'
                    }
                    
        except Exception as e:
            logger.error(f"Scraping error: {str(e)}")
            return {
                'status': 'error',
                'message': f'Scraping failed: {str(e)}'
            }
    
    async def get_captcha_image(self, page):
        """
        Extract CAPTCHA image from the page
        """
        try:
            # Look for CAPTCHA image element
            captcha_element = await page.query_selector('img[src*="captcha"], img[alt*="captcha"], img[id*="captcha"]')
            if not captcha_element:
                # Try to find audio element or other CAPTCHA indicators
                audio_element = await page.query_selector('audio')
                if audio_element:
                    audio_src = await audio_element.get_attribute('src')
                    return {'type': 'audio', 'src': audio_src}
                return None
            
            # Get image source
            img_src = await captcha_element.get_attribute('src')
            if img_src:
                # If it's a data URL, extract the base64 data
                if img_src.startswith('data:'):
                    return {'type': 'image', 'data': img_src}
                else:
                    # If it's a relative URL, make it absolute
                    full_url = urljoin(self.base_url, img_src)
                    return {'type': 'image', 'url': full_url}
                    
        except Exception as e:
            logger.error(f"CAPTCHA extraction error: {str(e)}")
            return None
    
    async def check_for_errors(self, page):
        """
        Check page for error messages
        """
        try:
            # Common error selectors
            error_selectors = [
                '.error', '.alert-danger', '.text-danger',
                '[class*="error"]', '[id*="error"]',
                'div:has-text("Invalid")', 'div:has-text("Error")',
                'div:has-text("not found")', 'div:has-text("No data")'
            ]
            
            for selector in error_selectors:
                error_element = await page.query_selector(selector)
                if error_element:
                    error_text = await error_element.inner_text()
                    if error_text.strip():
                        return error_text.strip()
            
            # Check if no results table is showing "No data available"
            no_data_element = await page.query_selector('td:has-text("No data available")')
            if no_data_element:
                return "No case found with the provided details"
                
            return None
            
        except Exception as e:
            logger.error(f"Error checking failed: {str(e)}")
            return None
    
    async def parse_case_results(self, html_content):
        """
        Parse HTML content to extract case information
        """
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # Look for results table
            results_table = soup.find('table')
            if not results_table:
                return None
            
            cases = []
            rows = results_table.find_all('tr')[1:]  # Skip header row
            
            for row in rows:
                cells = row.find_all('td')
                if len(cells) >= 4:
                    # Extract case information
                    case_info = {
                        'diary_number': cells[1].get_text(strip=True) if len(cells) > 1 else '',
                        'parties': cells[2].get_text(strip=True) if len(cells) > 2 else '',
                        'listing_info': cells[3].get_text(strip=True) if len(cells) > 3 else '',
                        'status': 'Active'
                    }
                    
                    # Parse parties (Petitioner Vs. Respondent)
                    parties_text = case_info['parties']
                    if ' Vs. ' in parties_text:
                        petitioner, respondent = parties_text.split(' Vs. ', 1)
                        case_info['petitioner'] = petitioner.strip()
                        case_info['respondent'] = respondent.strip()
                    else:
                        case_info['petitioner'] = parties_text
                        case_info['respondent'] = ''
                    
                    # Extract dates and court info from listing info
                    listing_text = case_info['listing_info']
                    case_info['next_hearing_date'] = self.extract_date(listing_text)
                    case_info['court_number'] = self.extract_court_number(listing_text)
                    
                    # Look for PDF links
                    pdf_links = []
                    for link in row.find_all('a', href=True):
                        href = link['href']
                        if href.endswith('.pdf') or 'pdf' in href.lower():
                            full_url = urljoin(self.base_url, href)
                            pdf_links.append({
                                'url': full_url,
                                'text': link.get_text(strip=True)
                            })
                    case_info['pdf_links'] = pdf_links
                    
                    cases.append(case_info)
            
            return cases if cases else None
            
        except Exception as e:
            logger.error(f"Parsing error: {str(e)}")
            return None
    
    def extract_date(self, text):
        """
        Extract date from text
        """
        try:
            # Look for date patterns (DD.MM.YYYY, DD/MM/YYYY, DD-MM-YYYY)
            date_patterns = [
                r'\d{2}\.\d{2}\.\d{4}',
                r'\d{2}/\d{2}/\d{4}',
                r'\d{2}-\d{2}-\d{4}'
            ]
            
            for pattern in date_patterns:
                match = re.search(pattern, text)
                if match:
                    date_str = match.group()
                    # Try to parse the date
                    for fmt in ['%d.%m.%Y', '%d/%m/%Y', '%d-%m-%Y']:
                        try:
                            return datetime.strptime(date_str, fmt).date()
                        except ValueError:
                            continue
            return None
        except Exception:
            return None
    
    def extract_court_number(self, text):
        """
        Extract court number from text
        """
        try:
            # Look for court number patterns
            court_match = re.search(r'Court\s*No\.?\s*(\d+)', text, re.IGNORECASE)
            if court_match:
                return court_match.group(1)
            
            # Look for other patterns like "Courtroom 5", "Room 10", etc.
            room_match = re.search(r'(?:Court)?Room\s*(\d+)', text, re.IGNORECASE)
            if room_match:
                return room_match.group(1)
                
            return None
        except Exception:
            return None

    async def download_pdf(self, pdf_url):
        """
        Download PDF file from given URL
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            response = requests.get(pdf_url, headers=headers, timeout=30)
            response.raise_for_status()
            
            return {
                'status': 'success',
                'content': response.content,
                'content_type': response.headers.get('content-type', 'application/pdf')
            }
            
        except Exception as e:
            logger.error(f"PDF download error: {str(e)}")
            return {
                'status': 'error',
                'message': f'Failed to download PDF: {str(e)}'
            }

# Initialize scraper instance
scraper = DelhiHighCourtScraper()
