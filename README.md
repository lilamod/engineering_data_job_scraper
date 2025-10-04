# Engineering Data Analyst Job Scraper

This project scrapes the Engineering Data Analyst job posting from the iCIMS careers site.

## Features
- Uses Selenium with ChromeDriver for dynamic content scraping.
- Extracts job title, location, description, requirements, and posting date.
- Saves output as JSON.
- Robust error handling and logging.

## Setup

1. Create a Python 3.8+ virtual environment (recommended):

```bash
python -m venv venv
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows

python run_scraper.py

uvicorn api:app --reload