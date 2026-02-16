import time
import logging
from typing import Dict, List, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup

from .base import BaseEngine
from .utils import extract_airport_code, format_date_videcom, wait
from .driver_manager import WebDriverManager
from .cloudflare import CloudflareHandler

logger = logging.getLogger(__name__)

class VidecomScraper(BaseEngine):
    """Scraper for Videcom based airlines - FINAL VERSION"""
    
    def __init__(self, headless: bool = False):
        self.driver_manager = WebDriverManager(headless=headless)
        self.cloudflare = CloudflareHandler()
        
    def scrape(self, airline: str, url: str, departure: str, arrival: str,
               date: str, adults: int = 1, children: int = 0, infants: int = 0) -> Optional[Dict]:
        """Scrape flights from Videcom airline"""
        driver = None
        try:
            print(f"\n🔍 Searching {airline}...")
            driver = self.driver_manager.create_driver(airline)
            driver.get(url)
            
            # Handle Cloudflare
            if not self.cloudflare.handle_protection(driver):
                return {
                    "airline": airline,
                    "success": False,
                    "error": "Cloudflare timeout",
                    "data": None
                }
            
            # Wait for form to load
            print("[WAIT] Looking for search form...")
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.ID, "Origin"))
            )
            print("✅ Search form found")
            
            # Fill form with improved method
            self._fill_form(driver, departure, arrival, date, adults, children, infants)
            
            # Submit search with improved method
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
                   date: str, adults: int, children: int, infants: int):
        """Fill Videcom search form with better waits and retry logic"""
        try:
            print("⏳ Waiting for form elements to be ready...")
            time.sleep(3)  # Initial wait for page to stabilize
            
            # Select one way trip
            try:
                one_way_label = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//label[@for='ReturnTrip2']"))
                )
                one_way_label.click()
                print("✅ One way selected")
            except Exception as e:
                print(f"⚠️ One way selection failed: {e}, trying JavaScript...")
                try:
                    driver.execute_script("document.querySelector('label[for=\"ReturnTrip2\"]')?.click();")
                    print("✅ One way selected via JavaScript")
                except:
                    print("⚠️ Could not select one way, may already be selected")
            time.sleep(2)
            
            formatted_date = format_date_videcom(date)
            
            # Set departure city with retry
            dep_code = extract_airport_code(departure)
            retry_count = 0
            while retry_count < 3:
                try:
                    origin_select = Select(WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.ID, "Origin"))
                    ))
                    found = False
                    for option in origin_select.options:
                        option_text = option.text.upper()
                        if dep_code in option_text:
                            origin_select.select_by_value(option.get_attribute("value"))
                            print(f"✅ Departure city selected: {dep_code}")
                            found = True
                            break
                    if found:
                        break
                    else:
                        print(f"⚠️ Airport code {dep_code} not found in options")
                        break
                except Exception as e:
                    retry_count += 1
                    print(f"⏳ Retrying departure city... ({retry_count}/3) - {str(e)}")
                    time.sleep(2)
            
            time.sleep(2)
            
            # Set arrival city with retry
            arr_code = extract_airport_code(arrival)
            retry_count = 0
            while retry_count < 3:
                try:
                    dest_select = Select(WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.ID, "Destination"))
                    ))
                    found = False
                    for option in dest_select.options:
                        option_text = option.text.upper()
                        if arr_code in option_text:
                            dest_select.select_by_value(option.get_attribute("value"))
                            print(f"✅ Arrival city selected: {arr_code}")
                            found = True
                            break
                    if found:
                        break
                    else:
                        print(f"⚠️ Airport code {arr_code} not found in options")
                        break
                except Exception as e:
                    retry_count += 1
                    print(f"⏳ Retrying arrival city... ({retry_count}/3) - {str(e)}")
                    time.sleep(2)
            
            time.sleep(2)
            
            # Set date
            try:
                date_field = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.ID, "departuredate"))
                )
                date_field.clear()
                date_field.send_keys(formatted_date)
                print(f"✅ Date set: {formatted_date}")
            except Exception as e:
                print(f"⚠️ Date field not found: {e}, trying JavaScript...")
                try:
                    driver.execute_script(f"document.getElementById('departuredate').value = '{formatted_date}';")
                    print(f"✅ Date set via JavaScript: {formatted_date}")
                except:
                    print("❌ Could not set date")
            
            # Set passengers with retry
            retry_count = 0
            while retry_count < 3:
                try:
                    adult_select = Select(driver.find_element(By.ID, "NumberOfAdults"))
                    adult_select.select_by_value(str(adults))
                    
                    child_select = Select(driver.find_element(By.ID, "NumberOfChildren"))
                    child_select.select_by_value(str(children))
                    
                    infant_select = Select(driver.find_element(By.ID, "NumberOfInfants"))
                    infant_select.select_by_value(str(infants))
                    
                    print(f"✅ Passengers set: {adults} adults, {children} children, {infants} infants")
                    break
                except Exception as e:
                    retry_count += 1
                    print(f"⏳ Retrying passenger selection... ({retry_count}/3) - {str(e)}")
                    time.sleep(2)
            
            time.sleep(2)
            print("✅ Form filled successfully")
            
        except Exception as e:
            print(f"❌ Error filling Videcom form: {e}")
            raise
    
    def _submit_search(self, driver: webdriver.Chrome) -> bool:
        """Submit Videcom search form with retry logic"""
        try:
            print("🔍 Submitting search...")
            time.sleep(2)
            
            # Try multiple times to click submit
            retry_count = 0
            submit_success = False
            
            while retry_count < 3 and not submit_success:
                try:
                    submit_button = WebDriverWait(driver, 10).until(
                        EC.element_to_be_clickable((By.ID, "submitButton"))
                    )
                    submit_button.click()
                    print("✅ Submit button clicked")
                    submit_success = True
                    break
                except Exception as e:
                    retry_count += 1
                    print(f"⏳ Retrying submit... ({retry_count}/3) - {str(e)}")
                    time.sleep(2)
                    
                    if retry_count == 2:
                        # Last resort: JavaScript click
                        try:
                            driver.execute_script("document.getElementById('submitButton')?.click();")
                            print("✅ JavaScript submit attempted")
                            submit_success = True
                        except:
                            print("❌ JavaScript submit failed")
            
            if not submit_success:
                print("❌ Could not submit form after multiple attempts")
                return False
            
            # Wait for results
            print("⏳ Waiting for results...")
            try:
                WebDriverWait(driver, 30).until(
                    EC.presence_of_element_located((By.ID, "calView_0"))
                )
                print("✅ Results loaded")
            except Exception as e:
                print(f"⚠️ Results may not have loaded: {e}")
                # Check if we're on a results page anyway
                if "calendar" in driver.current_url or "results" in driver.current_url:
                    print("✅ URL indicates results page, continuing...")
                else:
                    print("❌ Results did not load")
                    return False
            
            time.sleep(2)
            return True
            
        except Exception as e:
            print(f"❌ Error submitting search: {e}")
            return False
    
    def _extract_results(self, driver: webdriver.Chrome) -> Dict:
        """Extract flight results"""
        try:
            results = {}
            departure_flights = self._extract_flights_table(driver, "calView_0")
            if departure_flights:
                results["departure"] = departure_flights
                print(f"✅ Extracted {len(departure_flights)} flights")
            return results if results else None
        except Exception as e:
            print(f"❌ Error extracting results: {e}")
            return None
    
    def _extract_flights_table(self, driver: webdriver.Chrome, table_id: str) -> List[Dict]:
        """Extract flights from table"""
        try:
            table = driver.find_element(By.ID, table_id)
            table_html = table.get_attribute("outerHTML")
            soup = BeautifulSoup(table_html, "html.parser")
            
            flight_elements = soup.select(".flt-panel")
            flights = []
            
            for el in flight_elements:
                try:
                    flight_data = self._extract_flight_data(el)
                    if flight_data:
                        flights.append(flight_data)
                except Exception as e:
                    print(f"⚠️ Error extracting flight data: {e}")
                    continue
                    
            return flights
        except Exception as e:
            print(f"❌ Error extracting flights table: {e}")
            return []
    
    def _extract_flight_data(self, element) -> Optional[Dict]:
        """Extract individual flight data"""
        try:
            flight_data = {
                "flight_number": self._safe_extract(element, ".flightnumber"),
                "departure": {
                    "time": self._safe_extract(element, ".cal-Depart-time .time"),
                    "city": self._safe_extract(element, ".cal-Depart-time .city"),
                    "date": self._safe_extract(element, ".cal-Depart-time .flightDate"),
                },
                "arrival": {
                    "time": self._safe_extract(element, ".cal-Arrive-time .time"),
                    "city": self._safe_extract(element, ".cal-Arrive-time .city"),
                    "date": self._safe_extract(element, ".cal-Arrive-time .flightDate"),
                },
                "fares": []
            }
            
            for i in range(1, 4):
                fare_el = element.select_one(f".classband-panel-{i}")
                if fare_el:
                    price = self._safe_extract(fare_el, ".FareClass-price")
                    if price:
                        flight_data["fares"].append({
                            "type": fare_el.get("data-classband", f"Class_{i}"),
                            "price": price
                        })
            
            return flight_data if flight_data.get("flight_number") else None
        except Exception as e:
            print(f"⚠️ Error in _extract_flight_data: {e}")
            return None
    
    def _safe_extract(self, element, selector: str) -> Optional[str]:
        """Safely extract text from element"""
        try:
            found = element.select_one(selector)
            return found.text.strip() if found else None
        except:
            return None