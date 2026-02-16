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

class CraneScraper(BaseEngine):
    """Scraper for Crane.aero based airlines - FINAL VERSION"""
    
    def __init__(self, headless: bool = False):
        self.driver_manager = WebDriverManager(headless=headless)
        self.cloudflare = CloudflareHandler()
        
    def scrape(self, airline: str, url: str, departure: str, arrival: str, 
               date: str, adults: int = 1, children: int = 0, infants: int = 0) -> Optional[Dict]:
        """Scrape flights from Crane.aero airline"""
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
            
            # Wait for form
            print("[WAIT] Looking for search form...")
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CLASS_NAME, "trip-type-wrapper"))
            )
            print("✅ Search form found")
            time.sleep(2)
            
            # Fill form
            self._fill_form(driver, departure, arrival, date, adults, children, infants)
            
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
                   date: str, adults: int, children: int, infants: int):
        """Fill Crane search form"""
        try:
            # Click one way trip
            try:
                one_way_label = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "label[for='ONE_WAY']"))
                )
                one_way_label.click()
            except:
                driver.execute_script('document.querySelector("label[for=\\"ONE_WAY\\"]")?.click();')
            time.sleep(2)
            
            # Set departure city
            dep_code = extract_airport_code(departure)
            dep_script = f"""
                function extractCode(text) {{
                    const matches = [...text.matchAll(/\\(([^)]+)\\)/g)];
                    return matches.length ? matches[matches.length-1][1].toUpperCase() : '';
                }}
                var depSelect = document.getElementById('firstDepPort');
                if (depSelect) {{
                    for(var i=0; i<depSelect.options.length; i++) {{
                        if(extractCode(depSelect.options[i].text) == '{dep_code}') {{
                            depSelect.selectedIndex = i;
                            depSelect.dispatchEvent(new Event('change', {{ bubbles: true }}));
                            break;
                        }}
                    }}
                }}
            """
            driver.execute_script(dep_script)
            time.sleep(2)
            
            # Set arrival city
            arr_code = extract_airport_code(arrival)
            arr_script = f"""
                function extractCode(text) {{
                    const matches = [...text.matchAll(/\\(([^)]+)\\)/g)];
                    return matches.length ? matches[matches.length-1][1].toUpperCase() : '';
                }}
                var arrSelect = document.getElementById('firstArrPort');
                if (arrSelect) {{
                    for(var i=0; i<arrSelect.options.length; i++) {{
                        if(extractCode(arrSelect.options[i].text) == '{arr_code}') {{
                            arrSelect.selectedIndex = i;
                            arrSelect.dispatchEvent(new Event('change', {{ bubbles: true }}));
                            break;
                        }}
                    }}
                }}
            """
            driver.execute_script(arr_script)
            time.sleep(2)
            
            # Set date
            date_script = f"""
                var depDate = document.getElementById('oneWayDepartureDate');
                if (depDate) {{
                    depDate.value = '{date}';
                    depDate.dispatchEvent(new Event('change', {{ bubbles: true }}));
                }}
            """
            driver.execute_script(date_script)
            time.sleep(2)
            
            # Set passengers
            passenger_script = f"""
                var adultInput = document.getElementById('adultCount-desktop');
                var childInput = document.getElementById('childCount-desktop');
                var infantInput = document.getElementById('infantCount-desktop');
                
                if (adultInput) {{ 
                    adultInput.value = '{adults}'; 
                    adultInput.dispatchEvent(new Event('change', {{ bubbles: true }}));
                }}
                if (childInput) {{ 
                    childInput.value = '{children}'; 
                    childInput.dispatchEvent(new Event('change', {{ bubbles: true }}));
                }}
                if (infantInput) {{ 
                    infantInput.value = '{infants}'; 
                    infantInput.dispatchEvent(new Event('change', {{ bubbles: true }}));
                }}
            """
            driver.execute_script(passenger_script)
            time.sleep(2)
            
        except Exception as e:
            print(f"❌ Error filling Crane form: {e}")
            raise
    
    def _submit_search(self, driver: webdriver.Chrome) -> bool:
        """Submit Crane search form with improved retry logic and multiple selector attempts"""
        try:
            print("\n🔍 Submitting search...")
            
            # Wait a moment for any dynamic content to load
            time.sleep(2)
            
            # Multiple selectors for the search button
            selectors = [
                (By.CLASS_NAME, "js-submit-button"),
                (By.CSS_SELECTOR, "button[type='submit']"),
                (By.CSS_SELECTOR, "input[type='submit']"),
                (By.XPATH, "//button[contains(text(), 'Search')]"),
                (By.XPATH, "//button[contains(text(), 'Find Flights')]"),
                (By.XPATH, "//button[contains(text(), 'Search Flights')]"),
                (By.XPATH, "//button[contains(@class, 'submit')]"),
                (By.XPATH, "//button[contains(@class, 'search')]"),
                (By.XPATH, "//button[contains(@class, 'btn-primary')]")
            ]
            
            search_button = None
            used_selector = None
            
            for by, selector in selectors:
                try:
                    search_button = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((by, selector))
                    )
                    print(f"✅ Found search button with selector: {selector}")
                    used_selector = (by, selector)
                    break
                except:
                    continue
            
            if not search_button:
                # JavaScript fallback - try to find any button with search-related text
                print("🔄 Trying JavaScript to find any search button...")
                search_button = driver.execute_script("""
                    const buttons = document.querySelectorAll('button, input[type="submit"], input[type="button"]');
                    for (let btn of buttons) {
                        const text = btn.textContent?.toLowerCase() || btn.value?.toLowerCase() || '';
                        if (text.includes('search') || text.includes('find') || text.includes('submit') || 
                            text.includes('go') || text.includes('continue')) {
                            return btn;
                        }
                    }
                    return null;
                """)
                
                if search_button:
                    print("✅ Found search button via JavaScript")
            
            # After finding the search button, add a small delay and retry logic
            if search_button:
                try:
                    # Small delay before clicking
                    time.sleep(1)
                    # Try normal click
                    search_button.click()
                    print("✅ Search button clicked normally")
                    
                except Exception as e1:
                    print(f"⚠️ Normal click failed: {str(e1)}")
                    try:
                        # Try JavaScript click
                        driver.execute_script("arguments[0].click();", search_button)
                        print("✅ Search button clicked with JavaScript")
                        
                    except Exception as e2:
                        print(f"⚠️ JavaScript click failed: {str(e2)}")
                        try:
                            # If still fails, find the button again
                            print("🔄 Button became stale, finding it again...")
                            time.sleep(2)
                            
                            # Find button again using the same successful selector
                            if used_selector:
                                by, selector = used_selector
                                search_button = WebDriverWait(driver, 5).until(
                                    EC.element_to_be_clickable((by, selector))
                                )
                                search_button.click()
                                print("✅ Search button clicked after re-finding")
                            else:
                                # Try the JavaScript approach again
                                driver.execute_script("""
                                    const buttons = document.querySelectorAll('button, input[type="submit"]');
                                    for (let btn of buttons) {
                                        const text = btn.textContent?.toLowerCase() || btn.value?.toLowerCase() || '';
                                        if (text.includes('search') || text.includes('find')) {
                                            btn.click();
                                            return true;
                                        }
                                    }
                                    return false;
                                """)
                                print("✅ Search button clicked via JavaScript fallback")
                                
                        except Exception as e3:
                            print(f"❌ All click attempts failed: {str(e3)}")
                            return False
            else:
                print("❌ Could not find search button with any method")
                return False
            
            # Wait for results to load
            print("[WAIT] Waiting for results to load...")
            time.sleep(5)
            
            # Check for results with multiple selectors
            result_selectors = [
                (By.ID, "availability-flight-table-0"),
                (By.CLASS_NAME, "flight-results"),
                (By.CSS_SELECTOR, ".js-journey"),
                (By.XPATH, "//div[contains(@class, 'flight')]"),
                (By.CSS_SELECTOR, ".results-table"),
                (By.CSS_SELECTOR, ".search-results"),
                (By.CSS_SELECTOR, "[class*='result']"),
                (By.CSS_SELECTOR, "[class*='listing']")
            ]
            
            results_found = False
            for by, selector in result_selectors:
                try:
                    WebDriverWait(driver, 15).until(
                        EC.presence_of_element_located((by, selector))
                    )
                    print(f"✅ Results loaded successfully")
                    results_found = True
                    break
                except:
                    continue
            
            if not results_found:
                print("⚠️ Could not verify search results, but continuing anyway...")
            
            return True
            
        except Exception as e:
            print(f"❌ Error in _submit_search: {str(e)}")
            return False
    
    def _extract_results(self, driver: webdriver.Chrome) -> Dict:
        """Extract flight results"""
        try:
            results = {}
            
            # Try multiple possible table IDs
            table_ids = ["availability-flight-table-0", "flight-results", "results-table"]
            
            for table_id in table_ids:
                try:
                    departure_flights = self._extract_flights_table(driver, table_id)
                    if departure_flights:
                        results["departure"] = departure_flights
                        break
                except:
                    continue
            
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
            
            flight_elements = soup.select(".js-journey, .flight-item, .result-item")
            flights = []
            
            for el in flight_elements:
                try:
                    flight_data = self._extract_flight_data(el)
                    if flight_data:
                        flights.append(flight_data)
                except:
                    continue
                    
            return flights
        except:
            return []
    
    def _extract_flight_data(self, element) -> Optional[Dict]:
        """Extract individual flight data"""
        try:
            route_blocks = element.select(".desktop-route-block .info-block, .route-info, .flight-info")
            if len(route_blocks) < 2:
                return None
                
            departure_block, arrival_block = route_blocks[0], route_blocks[-1]
            
            flight_data = {
                "flight_number": self._safe_extract(element, ".flight-no, .flight-number, .flight-code"),
                "departure": {
                    "time": self._safe_extract(departure_block, ".time, .depart-time"),
                    "city": self._safe_extract(departure_block, ".port, .city, .airport"),
                    "date": self._safe_extract(departure_block, ".date, .depart-date"),
                },
                "arrival": {
                    "time": self._safe_extract(arrival_block, ".time, .arrive-time"),
                    "city": self._safe_extract(arrival_block, ".port, .city, .airport"),
                    "date": self._safe_extract(arrival_block, ".date, .arrive-date"),
                },
                "fares": []
            }
            
            # Extract fares
            fare_elements = element.select(".branded-fare-item, .fare-item, .price-option")
            fare_types = ["ECONOMY", "PREMIUM", "BUSINESS"]
            
            for i, fare_el in enumerate(fare_elements[:3]):
                price = self._safe_extract(fare_el, ".currency, .price, .amount")
                if price:
                    flight_data["fares"].append({
                        "type": fare_types[i] if i < len(fare_types) else f"Class_{i+1}",
                        "price": price
                    })
            
            return flight_data if flight_data["flight_number"] else None
        except:
            return None
    
    def _safe_extract(self, element, selector: str) -> Optional[str]:
        """Safely extract text from element using multiple selectors"""
        try:
            for sel in selector.split(", "):
                found = element.select_one(sel)
                if found:
                    return found.text.strip()
            return None
        except:
            return None