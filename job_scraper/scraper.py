# scraper.py
# Core scraping logic - Enhanced for iCIMS with specific selectors and regex parsing

import json
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from bs4 import BeautifulSoup
from .utils import clean_text, parse_requirements
import logging


logger = logging.getLogger(__name__)

def scrape_job_details(driver, url):
    """
    Scrape job details from the given URL using the provided Selenium driver.
    Enhanced for iCIMS: Specific selectors and regex-based requirement parsing.
    Returns a dictionary with extracted data.
    """
    job_data = {
        "scraped_at": datetime.now().isoformat(),
        "url": url,
        "title": None,
        "location": None,
        "description": None,
        "requirements": {
            "must_have": [],
            "good_to_have": [],
            "preferred": []
        },
        "other_details": {}
    }
    
    try:
        logger.info("Navigating to job URL...")
        driver.get(url)
        
        wait = WebDriverWait(driver, 20)
        
        # iCIMS-specific title selector
        title_selectors = ["h1.icims-JobTitle", ".jobTitle", "h1[class*='title']", "[data-automation-id='jobTitle']"]
        title_element = None
        for selector in title_selectors:
            try:
                title_element = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                break
            except TimeoutException:
                continue
        if title_element:
            job_data["title"] = clean_text(title_element.text)
            logger.info(f"Title: {job_data['title']}")
        else:
            logger.warning("Title not found with any selector.")
        
        # iCIMS-specific location selector
        location_selectors = [".icims-JobLocation", ".jobLocation", "[data-automation-id='jobLocation']", ".location"]
        for selector in location_selectors:
            try:
                location_element = driver.find_element(By.CSS_SELECTOR, selector)
                job_data["location"] = clean_text(location_element.text)
                logger.info(f"Location: {job_data['location']}")
                break
            except NoSuchElementException:
                continue
        
        # Description (main body)
        desc_selectors = [".icims-JobDescription", ".jobDescription", "[data-automation-id='jobDescription']", ".jobposting-body"]
        desc_element = None
        for selector in desc_selectors:
            try:
                desc_element = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                break
            except TimeoutException:
                continue
        if desc_element:
            job_data["description"] = clean_text(desc_element.text)
            logger.info("Description extracted.")
        else:
            logger.warning("Description not found.")
        
        # Enhanced requirements parsing using utils
        if job_data["description"]:
            job_data["requirements"] = parse_requirements(job_data["description"])
            logger.info(f"Parsed requirements: {len(job_data['requirements']['must_have'])} must-have, {len(job_data['requirements']['preferred'])} preferred.")
        
        # Other details (e.g., posting date)
        date_selectors = [".icims-JobDate", "[data-automation-id='jobDate']", ".posting-date"]
        for selector in date_selectors:
            try:
                date_element = driver.find_element(By.CSS_SELECTOR, selector)
                job_data["other_details"]["posting_date"] = clean_text(date_element.text)
                break
            except NoSuchElementException:
                continue
        
        # Take screenshot on success for verification (optional)
        try:
            screenshot_path = "scraped_page.png"
            driver.save_screenshot(screenshot_path)
            job_data["other_details"]["screenshot"] = screenshot_path
            logger.info(f"Screenshot saved: {screenshot_path}")
        except Exception as e:
            logger.warning(f"Screenshot failed: {e}")
        
        logger.info("Scraping finished successfully.")
        
    except Exception as e:
        logger.error(f"Error during scraping: {e}")
        # Screenshot on error for debugging
        try:
            driver.save_screenshot("error_screenshot.png")
            logger.info("Error screenshot saved: error_screenshot.png")
        except:
            pass
        raise
    
    return job_data