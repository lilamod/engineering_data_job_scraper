# api.py
# FastAPI wrapper for the job scraper - Demonstrates API integration with 1+ year FastAPI experience.
# Features: Pydantic models, GET/POST endpoints, direct driver management with try-finally cleanup,
# error handling, and Swagger docs. Runs as a microservice for on-demand scraping.
# Fixed: Proper param handling without faulty Depends calls; direct setup_driver invocation.

from fastapi import FastAPI, HTTPException, Query, Body
from pydantic import BaseModel, HttpUrl
from typing import Optional, Dict, Any
import logging
from contextlib import asynccontextmanager
from urllib.parse import unquote  # For URL decoding if needed
from selenium.common.exceptions import TimeoutException, WebDriverException
from job_scraper.driver_manager import setup_driver
# Import scraper components
from job_scraper.scraper import scrape_job_details
from job_scraper.driver_manager import setup_driver
# Logging setup (matches project)
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Pydantic Models for Request/Response
class JobRequest(BaseModel):
    url: HttpUrl  # Validates as valid URL
    headless: Optional[bool] = True
    proxy: Optional[str] = None
    download_timeout: Optional[int] = 120

class JobResponse(BaseModel):
    success: bool
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    scraped_at: Optional[str] = None

# FastAPI App Lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Log server start
    logger.info("FastAPI server starting...")
    yield
    # Shutdown: Cleanup (if needed, e.g., close pooled drivers)
    logger.info("FastAPI server shutting down...")

app = FastAPI(
    title="Engineering Data Analyst Job Scraper API",
    description="API for scraping job details from iCIMS and similar sites using Selenium.",
    version="1.0.0",
    lifespan=lifespan
)

# GET Endpoint: Simple URL via query param
@app.get("/scrape-job", response_model=JobResponse)
def scrape_job_get(
    url: HttpUrl = Query(..., description="Job URL to scrape"),
    headless: bool = Query(True, description="Run in headless mode"),
    proxy: Optional[str] = Query(None, description="Proxy server (e.g., http://proxy:port)"),
    download_timeout: int = Query(120, description="Download timeout in seconds")
):
    """
    Scrape job details via GET request.
    Example: /scrape-job?url=https://careers-aeieng.icims.com/jobs/5417/...
    """
    driver = None
    try:
        # Direct driver setup using provided params (no faulty Depends call)
        logger.info(f"Starting GET scrape for URL: {url}")
        driver = setup_driver(
            headless=headless,
            proxy=proxy,
            download_timeout=download_timeout
        )
        
        # Decode URL if needed (handles % encoding)
        decoded_url = unquote(str(url))
        job_data = scrape_job_details(driver, decoded_url)
        
        logger.info("GET scrape completed successfully.")
        return JobResponse(
            success=True,
            data=job_data,
            scraped_at=job_data.get("scraped_at")
        )
        
    except TimeoutException as e:
        logger.error(f"Timeout during GET scrape: {e}")
        return JobResponse(
            success=False,
            error=f"Page load timeout: {str(e)}. Try increasing timeout or check network."
        )
    except WebDriverException as e:
        logger.error(f"WebDriver error during GET scrape: {e}")
        return JobResponse(
            success=False,
            error=f"Browser automation failed: {str(e)}. Check ChromeDriver/Chrome versions."
        )
    except Exception as e:
        logger.error(f"Unexpected error during GET scrape: {e}")
        raise HTTPException(status_code=500, detail=f"Scraping failed: {str(e)}")
    finally:
        if driver:
            driver.quit()
            logger.info("Driver quit after GET request.")

# POST Endpoint: Structured body for more flexibility
@app.post("/scrape-job", response_model=JobResponse)
def scrape_job_post(
    request: JobRequest = Body(..., description="Job scraping request body")
):
    """
    Scrape job details via POST request.
    Example body: {"url": "https://careers-aeieng.icims.com/jobs/5417/...", "headless": true}
    """
    driver = None
    try:
        # Direct driver setup using request params
        logger.info(f"Starting POST scrape for URL: {request.url}")
        driver = setup_driver(
            headless=request.headless,
            proxy=request.proxy,
            download_timeout=request.download_timeout
        )
        
        # Decode URL if needed
        decoded_url = unquote(str(request.url))
        job_data = scrape_job_details(driver, decoded_url)
        
        logger.info("POST scrape completed successfully.")
        return JobResponse(
            success=True,
            data=job_data,
            scraped_at=job_data.get("scraped_at")
        )
        
    except TimeoutException as e:
        logger.error(f"Timeout during POST scrape: {e}")
        return JobResponse(
            success=False,
            error=f"Page load timeout: {str(e)}. Try increasing timeout or check network."
        )
    except WebDriverException as e:
        logger.error(f"WebDriver error during POST scrape: {e}")
        return JobResponse(
            success=False,
            error=f"Browser automation failed: {str(e)}. Check ChromeDriver/Chrome versions."
        )
    except Exception as e:
        logger.error(f"Unexpected error during POST scrape: {e}")
        raise HTTPException(status_code=500, detail=f"Scraping failed: {str(e)}")
    finally:
        if driver:
            driver.quit()
            logger.info("Driver quit after POST request.")

# Health Check Endpoint
@app.get("/health")
def health_check():
    """
    Simple health check endpoint.
    """
    return {"status": "healthy", "message": "Job Scraper API is running"}

# Root Endpoint
@app.get("/")
def root():
    """
    Welcome endpoint with API info.
    """
    return {
        "message": "Welcome to the Engineering Data Analyst Job Scraper API!",
        "docs": "/docs",
        "endpoints": {
            "GET /scrape-job": "Scrape via URL query param",
            "POST /scrape-job": "Scrape via JSON body",
            "GET /health": "Health check"
        }
    }

# # Run with: uvicorn api:app --reload
# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run(app, host="127.0.0.1", port=8000)