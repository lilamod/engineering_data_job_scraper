from fastapi import FastAPI, HTTPException, Query, Body
from pydantic import BaseModel, HttpUrl
from typing import Optional, Dict, Any
import logging
from urllib.parse import unquote
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, WebDriverException
import os
import time
import requests
from webdriver_manager.chrome import ChromeDriverManager

# Logging setup
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Hardcoded ChromeDriver path (adjust as needed)
DEFAULT_DRIVER_PATH = r"E:\work\Python\engineering_data_job_scraper\chromedriver.exe"

# Pydantic models
class JobRequest(BaseModel):
    url: HttpUrl
    headless: Optional[bool] = True
    proxy: Optional[str] = None
    download_timeout: Optional[int] = 120

class JobResponse(BaseModel):
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    scraped_at: Optional[str] = None

# Setup Selenium driver function
def setup_driver(headless=True, proxy=None, download_timeout=120):
    chrome_options = Options()
    if headless:
        chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--disable-infobars")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

    if proxy:
        chrome_options.add_argument(f"--proxy-server={proxy}")
        os.environ['WDM_HTTP_PROXY'] = proxy
        os.environ['WDM_HTTPS_PROXY'] = proxy

    service = None
    if os.path.exists(DEFAULT_DRIVER_PATH):
        logger.info(f"Using ChromeDriver at: {DEFAULT_DRIVER_PATH}")
        service = Service(DEFAULT_DRIVER_PATH)
    else:
        logger.warning(f"Manual ChromeDriver path not found: {DEFAULT_DRIVER_PATH}, trying webdriver-manager...")
        # Try webdriver-manager with retries
        max_retries = 3
        for attempt in range(max_retries):
            try:
                os.environ['WDM_DOWNLOAD_TIMEOUT'] = str(download_timeout)
                driver_path_auto = ChromeDriverManager(cache_valid_range=1).install()
                service = Service(driver_path_auto)
                logger.info(f"Auto-downloaded ChromeDriver at: {driver_path_auto}")
                break
            except (requests.exceptions.RequestException, Exception) as e:
                logger.warning(f"Attempt {attempt+1} to download ChromeDriver failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    raise RuntimeError("Failed to get ChromeDriver. Please download manually or set CHROMEDRIVER_PATH env var.")

    driver = webdriver.Chrome(service=service, options=chrome_options)
    driver.implicitly_wait(10)
    driver.set_page_load_timeout(60)
    logger.info("ChromeDriver setup completed.")
    return driver

# Dummy scrape_job_details function (replace with your actual scraper logic)
def scrape_job_details(driver, url):
    logger.info(f"Navigating to URL: {url}")
    driver.get(url)
    # Example scraping logic (replace with your actual scraping code)
    title = driver.title
    # Return dummy data for demonstration
    return {
        "title": title,
        "url": url,
        "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S")
    }

# FastAPI app
app = FastAPI(
    title="Engineering Data Analyst Job Scraper API",
    description="API for scraping job details from iCIMS and similar sites using Selenium.",
    version="1.0.0"
)

@app.get("/scrape-job", response_model=JobResponse)
def scrape_job_get(
    url: HttpUrl = Query(..., description="Job URL to scrape"),
    headless: bool = Query(True, description="Run in headless mode"),
    proxy: Optional[str] = Query(None, description="Proxy server (e.g., http://proxy:port)"),
    download_timeout: int = Query(120, description="Download timeout in seconds")
):
    driver = None
    try:
        logger.info(f"GET scrape request for URL: {url}")
        driver = setup_driver(headless=headless, proxy=proxy, download_timeout=download_timeout)
        decoded_url = unquote(str(url))
        job_data = scrape_job_details(driver, decoded_url)
        return JobResponse(success=True, data=job_data, scraped_at=job_data.get("scraped_at"))
    except TimeoutException as e:
        logger.error(f"Timeout error: {e}")
        return JobResponse(success=False, error=f"Timeout: {e}")
    except WebDriverException as e:
        logger.error(f"WebDriver error: {e}")
        return JobResponse(success=False, error=f"WebDriver error: {e}")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if driver:
            driver.quit()
            logger.info("Driver quit after GET request.")

@app.post("/scrape-job", response_model=JobResponse)
def scrape_job_post(request: JobRequest = Body(...)):
    driver = None
    try:
        logger.info(f"POST scrape request for URL: {request.url}")
        driver = setup_driver(headless=request.headless, proxy=request.proxy, download_timeout=request.download_timeout)
        decoded_url = unquote(str(request.url))
        job_data = scrape_job_details(driver, decoded_url)
        return JobResponse(success=True, data=job_data, scraped_at=job_data.get("scraped_at"))
    except TimeoutException as e:
        logger.error(f"Timeout error: {e}")
        return JobResponse(success=False, error=f"Timeout: {e}")
    except WebDriverException as e:
        logger.error(f"WebDriver error: {e}")
        return JobResponse(success=False, error=f"WebDriver error: {e}")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if driver:
            driver.quit()
            logger.info("Driver quit after POST request.")

@app.get("/health")
def health_check():
    return {"status": "healthy", "message": "Job Scraper API is running"}

@app.get("/")
def root():
    return {
        "message": "Welcome to the Engineering Data Analyst Job Scraper API!",
        "docs": "/docs",
        "endpoints": {
            "GET /scrape-job": "Scrape via URL query param",
            "POST /scrape-job": "Scrape via JSON body",
            "GET /health": "Health check"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)