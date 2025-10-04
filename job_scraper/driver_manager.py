# job_scraper/driver_manager.py
# Dedicated module for ChromeDriver setup - Breaks circular imports.
# NEW: Auto-detects version mismatch and falls back to webdriver-manager.
# Imports only standard libs and Selenium; no project dependencies.

import logging
import os
import time
import requests
import subprocess
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import WebDriverException

logger = logging.getLogger(__name__)

# Hardcoded manual driver path (your provided path)
DEFAULT_DRIVER_PATH = r"E:\work\Python\engineering_data_job_scraper\chromedriver.exe"

def get_chrome_version():
    """Get installed Chrome version using subprocess."""
    try:
        result = subprocess.run(
            [r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--version"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            version = result.stdout.strip().split()[-1]  # e.g., "140.0.7339.208"
            major_version = version.split('.')[0]  # e.g., "140"
            return major_version
        else:
            logger.warning("Could not detect Chrome version via subprocess.")
            return None
    except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
        logger.warning(f"Failed to get Chrome version: {e}")
        return None

def get_chromedriver_version(driver_path):
    """Get ChromeDriver version using subprocess."""
    try:
        result = subprocess.run(
            [driver_path, "--version"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            version = result.stdout.strip().split()[-1]  # e.g., "114.0.5735.90"
            major_version = version.split('.')[0]  # e.g., "114"
            return major_version
        else:
            logger.warning("Could not detect ChromeDriver version.")
            return None
    except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
        logger.warning(f"Failed to get ChromeDriver version: {e}")
        return None

def is_driver_compatible(driver_path, chrome_major_version):
    """Check if manual ChromeDriver major version matches Chrome's."""
    if not os.path.exists(driver_path):
        return False
    driver_major = get_chromedriver_version(driver_path)
    if driver_major and chrome_major_version:
        compatible = driver_major == chrome_major_version
        logger.info(f"Chrome version: {chrome_major_version}, Driver version: {driver_major}, Compatible: {compatible}")
        return compatible
    return False  # If can't detect, assume incompatible to force fallback

def setup_driver(headless=True, driver_path=None, proxy=None, download_timeout=120):
    """
    Setup Selenium Chrome WebDriver.
    - Checks manual path for compatibility first.
    - Falls back to webdriver-manager if manual is missing or incompatible.
    """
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
    driver = None
    
    # Get Chrome version for compatibility check
    chrome_major = get_chrome_version()
    
    # Use provided or hardcoded path first, but check compatibility
    effective_path = driver_path or DEFAULT_DRIVER_PATH
    if os.path.exists(effective_path) and is_driver_compatible(effective_path, chrome_major):
        logger.info(f"Using compatible manual ChromeDriver at: {effective_path}")
        service = Service(effective_path)
    else:
        if os.path.exists(effective_path):
            logger.warning(f"Manual ChromeDriver at {effective_path} is incompatible or version mismatch. Falling back to auto-download.")
        else:
            logger.warning(f"Manual path not found: {effective_path}. Falling back to auto-download.")
    
    # Fallback to auto-download with retries if manual failed/incompatible
    if not service:
        max_retries = 3
        for attempt in range(max_retries):
            try:
                logger.info(f"Auto-download attempt {attempt + 1}/{max_retries}...")
                os.environ['WDM_DOWNLOAD_TIMEOUT'] = str(download_timeout)
                # webdriver-manager auto-matches to your Chrome version
                driver_path_auto = ChromeDriverManager(cache_valid_range=1).install()
                service = Service(driver_path_auto)
                logger.info(f"Auto-downloaded compatible ChromeDriver: {driver_path_auto}")
                break
            except (requests.exceptions.RequestException, Exception) as e:
                logger.warning(f"Attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    # Final fallback to env var
                    env_path = os.getenv('CHROMEDRIVER_PATH')
                    if env_path and os.path.exists(env_path):
                        logger.info(f"Using env var path: {env_path}")
                        service = Service(env_path)
                    else:
                        raise RuntimeError(
                            f"No compatible ChromeDriver available. "
                            f"Update manual driver to match Chrome {chrome_major} or ensure internet for auto-download. Error: {e}"
                        )
    
    try:
        driver = webdriver.Chrome(service=service, options=chrome_options)
        driver.implicitly_wait(10)  
        driver.set_page_load_timeout(60)
        logger.info("ChromeDriver setup completed.")
        return driver
    except WebDriverException as e:
        logger.error(f"ChromeDriver init failed: {e}")
        raise RuntimeError(f"Failed to initialize ChromeDriver: {e}")