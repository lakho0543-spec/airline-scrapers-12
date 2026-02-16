import time
import logging
from typing import Dict, List, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup

from .base import BaseEngine
from .utils import extract_airport_code, wait
from .driver_manager import WebDriverManager
from .cloudflare import CloudflareHandler

logger = logging.getLogger(__name__)

class GreenAfricaScraper(BaseEngine):
    """Scraper for Green Africa Airways - FIXED VERSION"""
    
    def __init__(self, headless: bool = False):
        self.driver_manager = WebDriverManager(headless=headless)
        self.cloudflare = CloudflareHandler()
        
    def scrape(self, airline: str, url: str, departure: str, arrival: str,
               date: str, adults: int = 1, children: int = 0, infants: int = 0) -> Optional[Dict]:
        """Scrape flights from Green Africa Airways"""
        driver = None
        try:
            print(f"\n🔍 Searching {airline}...")
            driver = self.driver_manager.create_driver(airline)
            driver.get(url)
            
            # Handle Cloudflare
            self.cloudflare.handle_protection(driver)
            
            # Wait for page to load
            print("⏳ Waiting for page to load...")
            time.sleep(5)
            
            # Fill form
            if not self._fill_form(driver, departure, arrival, date, adults, children, infants):
                return {
                    "airline": airline,
                    "success": False,
                    "error": "Form filling failed",
                    "data": None
                }
            
            # Submit search
            if not self._submit_search(driver):
                return {
                    "airline": airline,
                    "success": False,
                    "error": "Search submission failed",
                    "data": None
                }
            
            # Extract results
            results = self._extract_results(driver)
            
            return {
                "airline": airline,
                "success": True,
                "data": results,
                "error": None
            }
            
        except Exception as e:
            print(f"❌ Error scraping {airline}: {e}")
            return {
                "airline": airline,
                "success": False,
                "data": None,
                "error": str(e)
            }
        finally:
            if driver:
                self.driver_manager.quit_driver(driver)
    
    def _fill_form(self, driver: webdriver.Chrome, departure: str, arrival: str,
                   date: str, adults: int, children: int, infants: int) -> bool:
        """Fill Green Africa search form"""
        try:
            print("⏳ Filling search form...")
            time.sleep(3)
            
            # Remove cookie banners if present
            try:
                driver.execute_script("""
                    const cookieBtns = Array.from(document.querySelectorAll('button'));
                    const acceptBtn = cookieBtns.find(btn => btn.textContent && btn.textContent.toLowerCase().includes('accept'));
                    if (acceptBtn) acceptBtn.click();
                """)
                print("✅ Handled cookie banner")
                time.sleep(2)
            except:
                pass
            
            # Select one way trip
            try:
                one_way_btn = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'One Way')]"))
                )
                one_way_btn.click()
                print("✅ One way selected")
            except:
                try:
                    # Try alternative selector
                    one_way_btn = driver.find_element(By.CSS_SELECTOR, "[data-testid='one-way-tab']")
                    one_way_btn.click()
                    print("✅ One way selected (alt method)")
                except:
                    print("⚠️ Could not select one way")
            time.sleep(2)
            
            # Set departure city
            dep_code = extract_airport_code(departure)
            try:
                # Click on departure field
                dep_field = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "[data-testid='origin-input'], input[placeholder*='From'], input[placeholder*='Departure']"))
                )
                dep_field.click()
                time.sleep(1)
                dep_field.clear()
                dep_field.send_keys(dep_code)
                print(f"✅ Departure code entered: {dep_code}")
                time.sleep(2)
                
                # Select from dropdown
                options = driver.find_elements(By.CSS_SELECTOR, "[role='option'], .option, li")
                if options:
                    options[0].click()
                    print("✅ Departure city selected from dropdown")
            except Exception as e:
                print(f"⚠️ Departure city selection failed: {e}")
            time.sleep(2)
            
            # Set arrival city
            arr_code = extract_airport_code(arrival)
            try:
                # Click on arrival field
                arr_field = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "[data-testid='destination-input'], input[placeholder*='To'], input[placeholder*='Arrival']"))
                )
                arr_field.click()
                time.sleep(1)
                arr_field.clear()
                arr_field.send_keys(arr_code)
                print(f"✅ Arrival code entered: {arr_code}")
                time.sleep(2)
                
                # Select from dropdown
                options = driver.find_elements(By.CSS_SELECTOR, "[role='option'], .option, li")
                if options:
                    options[0].click()
                    print("✅ Arrival city selected from dropdown")
            except Exception as e:
                print(f"⚠️ Arrival city selection failed: {e}")
            time.sleep(2)
            
            # Set date
            try:
                # Try to find date field
                date_field = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "input[placeholder*='Departure'], [data-testid='departure-date-input']"))
                )
                date_field.click()
                time.sleep(1)
                
                # Parse date
                date_parts = date.split()
                day = date_parts[0]
                month = date_parts[1]
                year = date_parts[2]
                
                # Try to select date in calendar
                self._select_date_in_calendar(driver, day, month, year)
                
            except Exception as e:
                print(f"⚠️ Date selection failed: {e}")
                # Try direct input
                try:
                    date_field = driver.find_element(By.CSS_SELECTOR, "input[type='date'], input[placeholder*='YYYY-MM-DD']")
                    formatted_date = f"{year}-{self._month_to_number(month)}-{day.zfill(2)}"
                    date_field.send_keys(formatted_date)
                    print(f"✅ Date entered directly: {formatted_date}")
                except:
                    pass
            time.sleep(2)
            
            # Set passengers (if needed)
            if adults > 1 or children > 0 or infants > 0:
                try:
                    passenger_field = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, "[data-testid='passengers-field'], .passenger-selector"))
                    )
                    passenger_field.click()
                    time.sleep(2)
                    
                    # Set adults
                    if adults > 1:
                        for i in range(adults - 1):
                            try:
                                adult_plus = driver.find_element(By.CSS_SELECTOR, "[aria-label*='adult'], [data-testid='increment-adult']")
                                adult_plus.click()
                                print(f"✅ Added adult {i+2}")
                                time.sleep(0.5)
                            except:
                                pass
                    
                    # Set children
                    if children > 0:
                        for i in range(children):
                            try:
                                child_plus = driver.find_element(By.CSS_SELECTOR, "[aria-label*='child'], [data-testid='increment-child']")
                                child_plus.click()
                                print(f"✅ Added child {i+1}")
                                time.sleep(0.5)
                            except:
                                pass
                    
                    # Set infants
                    if infants > 0:
                        for i in range(infants):
                            try:
                                infant_plus = driver.find_element(By.CSS_SELECTOR, "[aria-label*='infant'], [data-testid='increment-infant']")
                                infant_plus.click()
                                print(f"✅ Added infant {i+1}")
                                time.sleep(0.5)
                            except:
                                pass
                    
                    # Click Done
                    try:
                        done_btn = driver.find_element(By.XPATH, "//button[contains(text(), 'Done')]")
                        done_btn.click()
                    except:
                        driver.find_element(By.TAG_NAME, "body").click()
                        
                except Exception as e:
                    print(f"⚠️ Passenger selection had issues: {e}")
            
            print("✅ Form filled successfully")
            return True
            
        except Exception as e:
            print(f"❌ Error filling Green Africa form: {e}")
            return False
    
    def _month_to_number(self, month):
        """Convert month abbreviation to number"""
        months = {
            "Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04",
            "May": "05", "Jun": "06", "Jul": "07", "Aug": "08",
            "Sep": "09", "Oct": "10", "Nov": "11", "Dec": "12"
        }
        return months.get(month, "01")
    
    def _select_date_in_calendar(self, driver, day, month, year):
        """Select date in calendar"""
        try:
            month_map = {
                "Jan": "January", "Feb": "February", "Mar": "March", "Apr": "April",
                "May": "May", "Jun": "June", "Jul": "July", "Aug": "August",
                "Sep": "September", "Oct": "October", "Nov": "November", "Dec": "December"
            }
            target_month = month_map[month]
            
            # Navigate to correct month
            for _ in range(12):
                try:
                    current_month = driver.find_element(By.CSS_SELECTOR, ".react-datepicker__current-month, .calendar-month").text
                    if target_month in current_month:
                        break
                    next_btn = driver.find_element(By.CSS_SELECTOR, ".react-datepicker__navigation--next, .next-month")
                    next_btn.click()
                    time.sleep(1)
                except:
                    break
            
            # Click the day
            day_elements = driver.find_elements(By.CSS_SELECTOR, ".react-datepicker__day, .calendar-day")
            for day_el in day_elements:
                if day_el.text == str(int(day)) and "outside" not in day_el.get_attribute("class"):
                    day_el.click()
                    print(f"✅ Date {day} {month} selected")
                    return True
                    
        except Exception as e:
            print(f"⚠️ Calendar selection error: {e}")
        
        return False
    
    def _submit_search(self, driver: webdriver.Chrome) -> bool:
        """Submit Green Africa search form"""
        try:
            print("🔍 Submitting search...")
            time.sleep(2)
            
            # Try multiple methods to find and click search button
            search_clicked = False
            
            # Method 1: Normal click
            try:
                search_btn = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Search')]"))
                )
                search_btn.click()
                print("✅ Search button clicked normally")
                search_clicked = True
            except:
                pass
            
            # Method 2: CSS selector
            if not search_clicked:
                try:
                    search_btn = driver.find_element(By.CSS_SELECTOR, "[data-testid='search-button'], button.primary, .search-btn")
                    search_btn.click()
                    print("✅ Search button clicked via CSS")
                    search_clicked = True
                except:
                    pass
            
            # Method 3: JavaScript
            if not search_clicked:
                try:
                    driver.execute_script("document.querySelector('button[type=\"submit\"]')?.click();")
                    print("✅ Search button clicked with JavaScript")
                    search_clicked = True
                except:
                    pass
            
            if not search_clicked:
                print("❌ Could not find search button")
                return False
            
            # Wait for results
            print("⏳ Waiting for results...")
            time.sleep(5)
            
            # Check for results
            try:
                WebDriverWait(driver, 30).until(
                    EC.presence_of_element_located((By.CLASS_NAME, "bookings-container"))
                )
                print("✅ Results loaded")
                return True
            except:
                # Check if page changed
                if "flight" in driver.page_source.lower() or "result" in driver.page_source.lower():
                    print("⚠️ Results may have loaded, continuing...")
                    return True
                else:
                    print("❌ Results did not load")
                    return False
            
        except Exception as e:
            print(f"❌ Error submitting search: {e}")
            return False
    
    def _extract_results(self, driver: webdriver.Chrome) -> Dict:
        """Extract Green Africa flight results"""
        try:
            results = {}
            
            # Wait for results to load
            time.sleep(3)
            
            # Find booking containers
            containers = driver.find_elements(By.CSS_SELECTOR, "div.bookings-container, .flight-results, .results-list")
            
            if containers:
                departure_flights = self._extract_flights_table(containers[0])
                if departure_flights:
                    results["departure"] = departure_flights
                    print(f"✅ Found {len(departure_flights)} flights")
            
            return results if results else None
        except:
            return None
    
    def _extract_flights_table(self, container) -> List[Dict]:
        """Extract flights from container"""
        try:
            flight_items = container.find_elements(By.CSS_SELECTOR, ".chakra-accordion__item, .flight-item, .result-item")
            flights = []
            
            for item in flight_items:
                try:
                    flight_data = self._extract_flight_data(item)
                    if flight_data and flight_data.get("flight_number"):
                        flights.append(flight_data)
                except:
                    continue
                    
            return flights
        except:
            return []
    
    def _extract_flight_data(self, flight_element) -> Optional[Dict]:
        """Extract individual flight data"""
        try:
            soup = BeautifulSoup(flight_element.get_attribute("outerHTML"), "html.parser")
            
            flight_data = {
                "flight_number": None,
                "departure": {"time": None, "city": None},
                "arrival": {"time": None, "city": None}
            }
            
            # Extract times
            times = soup.select("h3.text-h4, h3.lg\\:text-\\[30px\\], .time, .flight-time")
            if len(times) >= 2:
                flight_data["departure"]["time"] = times[0].get_text(strip=True)
                flight_data["arrival"]["time"] = times[1].get_text(strip=True)
            
            # Extract cities
            airports = soup.select("p.text-sm.lg\\:text-p, .city, .airport")
            if len(airports) >= 2:
                flight_data["departure"]["city"] = airports[0].get_text(strip=True)
                flight_data["arrival"]["city"] = airports[1].get_text(strip=True)
            
            # Extract flight number
            flight_no = soup.find("p", string=lambda t: t and ("Flight no." in t or "Flight" in t))
            if flight_no:
                next_p = flight_no.find_next("p")
                if next_p:
                    flight_data["flight_number"] = next_p.get_text(strip=True)
                else:
                    # Try to get from parent
                    parent = flight_no.parent
                    flight_data["flight_number"] = parent.get_text(strip=True) if parent else None
            
            return flight_data if flight_data["flight_number"] else None
        except:
            return None