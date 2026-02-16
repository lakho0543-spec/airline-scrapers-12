import undetected_chromedriver as uc
import logging
import os
import time

class WebDriverManager:
    """Create undetected Chrome WebDriver instances - FINAL VERSION"""
    
    def __init__(self, headless: bool = False):
        self.headless = headless
        self.logger = logging.getLogger(__name__)
        
    def create_driver(self, airline_name: str = None) -> uc.Chrome:
        """Create undetected Chrome driver that bypasses Cloudflare"""
        try:
            # Use persistent profile to keep Cloudflare cookies
            profile_dir = os.path.join(os.path.expanduser("~"), "chrome_profile_flight")
            os.makedirs(profile_dir, exist_ok=True)
            
            options = uc.ChromeOptions()
            
            # Essential options only
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            options.add_argument("--window-size=1366,768")
            options.add_argument("--lang=en-NG,en")
            options.add_argument("--disable-blink-features=AutomationControlled")
            options.add_argument(f"--user-data-dir={profile_dir}")
            options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36")
            
            if self.headless:
                options.add_argument("--headless=new")
            
            # Chrome executable path
            chrome_path = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"
            
            print(f" Launching Chrome...")
            
            # Create undetected driver
            driver = uc.Chrome(
                options=options,
                browser_executable_path=chrome_path,
                version_main=145,
                headless=self.headless
            )
            
            # Set timeouts
            driver.set_page_load_timeout(30)
            driver.implicitly_wait(10)
            
            print(f" Chrome driver created successfully")
            return driver
            
        except Exception as e:
            print(f" Failed to create driver: {e}")
            raise
    
    def quit_driver(self, driver):
        """Safely quit driver"""
        if not driver:
            return
        try:
            driver.quit()
            time.sleep(1)
        except:
            pass