import time
import logging
from typing import Dict, List, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup

from .base import BaseEngine
from .utils import wait
from .driver_manager import WebDriverManager

logger = logging.getLogger(__name__)

class OverlandScraper(BaseEngine):
    """Scraper for Overland Airways - IMPROVED VERSION"""
    
    def __init__(self, headless: bool = False):
        self.driver_manager = WebDriverManager(headless=headless)
        
    def scrape(self, airline: str, url: str, departure: str, arrival: str,
               date: str, adults: int = 1, children: int = 0, infants: int = 0) -> Optional[Dict]:
        """Scrape flights from Overland Airways"""
        driver = None
        try:
            print(f"\n🔍 Searching {airline}...")
            driver = self.driver_manager.create_driver(airline)
            driver.get(url)
            
            # Wait for page to fully load
            print("⏳ Waiting for page to load...")
            time.sleep(5)
            
            # Handle cookie banner if present
            try:
                cookie_banner = WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.ID, "cookieBanner"))
                )
                if cookie_banner.is_displayed():
                    accept_button = cookie_banner.find_element(By.CSS_SELECTOR, ".cookiesbtn-primary")
                    accept_button.click()
                    print("✅ Cookie banner accepted")
                    time.sleep(2)
            except:
                print("ℹ️ No cookie banner found")
            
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
        """Fill Overland search form with better waits"""
        try:
            print("⏳ Filling search form...")
            
            # Wait for form to be ready
            time.sleep(3)
            
            # Set trip type to One Way
            try:
                trip_type_select = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, ".flightType .comboHolder select"))
                )
                Select(trip_type_select).select_by_value("OW")
                print("✅ Trip type set to One Way")
                time.sleep(2)
            except Exception as e:
                print(f"⚠️ Could not set trip type: {e}")
                # Try JavaScript fallback
                driver.execute_script("document.querySelector('.flightType .comboHolder select').value = 'OW';")
                time.sleep(1)
            
            # Extract city names
            dep_city = departure.split("(")[0].strip().upper()
            arr_city = arrival.split("(")[0].strip().upper()
            
            # Set departure city
            try:
                departure_input = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.ID, "flightFrom"))
                )
                departure_input.click()
                time.sleep(1)
                departure_input.clear()
                departure_input.send_keys(dep_city[:3])
                print(f"✅ Departure city set: {dep_city[:3]}")
                time.sleep(2)
            except Exception as e:
                print(f"⚠️ Could not set departure city: {e}")
                # Try JavaScript
                driver.execute_script(f"document.getElementById('flightFrom').value = '{dep_city[:3]}';")
                time.sleep(1)
            
            # Set arrival city
            try:
                arrival_input = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.ID, "flightTo"))
                )
                arrival_input.click()
                time.sleep(1)
                arrival_input.clear()
                arrival_input.send_keys(arr_city[:3])
                print(f"✅ Arrival city set: {arr_city[:3]}")
                time.sleep(2)
            except Exception as e:
                print(f"⚠️ Could not set arrival city: {e}")
                driver.execute_script(f"document.getElementById('flightTo').value = '{arr_city[:3]}';")
                time.sleep(1)
            
            # Convert date format
            date_parts = date.split()
            month_map = {
                "Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04",
                "May": "05", "Jun": "06", "Jul": "07", "Aug": "08",
                "Sep": "09", "Oct": "10", "Nov": "11", "Dec": "12"
            }
            formatted_date = f"{date_parts[0]}/{month_map[date_parts[1]]}/{date_parts[2]}"
            
            # Set date
            try:
                date_field = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.ID, "flightDepart"))
                )
                date_field.clear()
                date_field.send_keys(formatted_date)
                print(f"✅ Date set: {formatted_date}")
            except Exception as e:
                print(f"⚠️ Could not set date: {e}")
                driver.execute_script(f"document.getElementById('flightDepart').value = '{formatted_date}';")
            
            time.sleep(3)
            
            # Wait for overlay to disappear
            try:
                WebDriverWait(driver, 10).until(
                    EC.invisibility_of_element_located((By.ID, "overlay1"))
                )
            except:
                print("⚠️ Overlay wait timeout, continuing...")
            
            # Set passengers
            try:
                passengers_input = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.ID, "flightForm_passengers"))
                )
                passengers_input.click()
                print("✅ Passengers dropdown opened")
                time.sleep(2)
                
                # Set adults
                if adults > 1:
                    for i in range(adults - 1):
                        try:
                            adult_plus = WebDriverWait(driver, 3).until(
                                EC.element_to_be_clickable((By.CSS_SELECTOR, ".passPop_plus[aria-controls='passAdults']"))
                            )
                            adult_plus.click()
                            print(f"✅ Added adult {i+2}")
                            time.sleep(0.5)
                        except:
                            print(f"⚠️ Could not add adult {i+2}, trying JavaScript")
                            driver.execute_script("document.querySelector('.passPop_plus[aria-controls=\"passAdults\"]').click();")
                            time.sleep(0.5)
                
                # Set children
                if children > 0:
                    for i in range(children):
                        try:
                            child_plus = WebDriverWait(driver, 3).until(
                                EC.element_to_be_clickable((By.CSS_SELECTOR, ".passPop_plus[aria-controls='passChildren']"))
                            )
                            child_plus.click()
                            print(f"✅ Added child {i+1}")
                            time.sleep(0.5)
                        except:
                            print(f"⚠️ Could not add child {i+1}, trying JavaScript")
                            driver.execute_script("document.querySelector('.passPop_plus[aria-controls=\"passChildren\"]').click();")
                            time.sleep(0.5)
                
                # Set infants
                if infants > 0:
                    for i in range(infants):
                        try:
                            infant_plus = WebDriverWait(driver, 3).until(
                                EC.element_to_be_clickable((By.CSS_SELECTOR, ".passPop_plus[aria-controls='passInfants']"))
                            )
                            infant_plus.click()
                            print(f"✅ Added infant {i+1}")
                            time.sleep(0.5)
                        except:
                            print(f"⚠️ Could not add infant {i+1}, trying JavaScript")
                            driver.execute_script("document.querySelector('.passPop_plus[aria-controls=\"passInfants\"]').click();")
                            time.sleep(0.5)
                
                # Click Done
                try:
                    done_button = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Done')]"))
                    )
                    done_button.click()
                    print("✅ Done button clicked")
                except:
                    print("⚠️ Could not click Done, trying JavaScript")
                    driver.execute_script("document.querySelector('button:contains(\"Done\")')?.click();")
                
                time.sleep(2)
                
            except Exception as e:
                print(f"⚠️ Passenger selection had issues: {e}")
                # Try to close any open dropdown
                try:
                    driver.find_element(By.TAG_NAME, "body").click()
                except:
                    pass
            
            print("✅ Form filled successfully")
            return True
            
        except Exception as e:
            print(f"❌ Error filling Overland form: {e}")
            return False
    
    def _submit_search(self, driver: webdriver.Chrome) -> bool:
        """Submit Overland search form"""
        try:
            print("🔍 Submitting search...")
            time.sleep(2)
            
            # Try multiple methods to click search button
            search_clicked = False
            
            # Method 1: Normal click
            try:
                search_button = driver.find_element(By.CSS_SELECTOR, '#avl input[type="submit"]')
                search_button.click()
                print("✅ Search button clicked normally")
                search_clicked = True
            except:
                pass
            
            # Method 2: JavaScript click
            if not search_clicked:
                try:
                    driver.execute_script("document.querySelector('#avl input[type=\"submit\"]').click();")
                    print("✅ Search button clicked with JavaScript")
                    search_clicked = True
                except:
                    pass
            
            # Method 3: Find any submit button
            if not search_clicked:
                try:
                    submit_buttons = driver.find_elements(By.CSS_SELECTOR, "input[type='submit'], button[type='submit']")
                    if submit_buttons:
                        driver.execute_script("arguments[0].click();", submit_buttons[0])
                        print("✅ Found and clicked a submit button")
                        search_clicked = True
                except:
                    pass
            
            if not search_clicked:
                print("❌ Could not find search button")
                return False
            
            # Wait for results
            print("⏳ Waiting for results...")
            try:
                WebDriverWait(driver, 30).until(
                    EC.presence_of_element_located((By.CLASS_NAME, "flightItem"))
                )
                print("✅ Results loaded")
                time.sleep(2)
                return True
            except:
                # Check if page changed
                if "flight" in driver.page_source.lower():
                    print("⚠️ Results may have loaded, continuing...")
                    return True
                else:
                    print("❌ Results did not load")
                    return False
            
        except Exception as e:
            print(f"❌ Error submitting search: {e}")
            return False
    
    def _extract_results(self, driver: webdriver.Chrome) -> Dict:
        """Extract Overland flight results"""
        try:
            results = {}
            
            # Wait a moment for results to fully render
            time.sleep(2)
            
            # Try multiple possible container IDs
            container_ids = ["outboundFlightListContainer", "flightList", "results"]
            
            for container_id in container_ids:
                try:
                    departure_flights = self._extract_flights_table(driver, container_id)
                    if departure_flights:
                        results["departure"] = departure_flights
                        print(f"✅ Found {len(departure_flights)} flights")
                        break
                except:
                    continue
            
            return results if results else None
        except:
            return None
    
    def _extract_flights_table(self, driver: webdriver.Chrome, table_id: str) -> List[Dict]:
        """Extract flights from Overland table"""
        try:
            table = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.ID, table_id))
            )
            
            flight_elements = table.find_elements(By.CLASS_NAME, "flightItemNew")
            flights = []
            
            for flight in flight_elements:
                try:
                    flight_data = self._extract_flight_data(flight)
                    if flight_data and flight_data.get("flight_number"):
                        flights.append(flight_data)
                except:
                    continue
                    
            return flights
        except:
            return []
    
    def _extract_flight_data(self, flight_element) -> Optional[Dict]:
        """Extract individual Overland flight data"""
        try:
            soup = BeautifulSoup(flight_element.get_attribute("outerHTML"), "html.parser")
            
            flight_data = {
                "flight_number": None,
                "departure": {"time": None, "city": None, "date": None},
                "arrival": {"time": None, "city": None, "date": None},
                "price": None,
                "status": None
            }
            
            # Flight number
            title_right = soup.select_one(".flightItem_titleRight strong")
            if title_right:
                flight_data["flight_number"] = title_right.text.strip()
            
            # Departure
            try:
                depart_block = soup.select(".flightItem_titleLeft .flightItem_titleTime")[0]
                flight_data["departure"]["time"] = depart_block.select_one("strong").text.strip()
                depart_info = depart_block.select_one("span").text.strip()
                if "|" in depart_info:
                    depart_date, depart_city = depart_info.split("|")
                    flight_data["departure"]["date"] = depart_date.strip()
                    flight_data["departure"]["city"] = depart_city.strip()
            except:
                pass
            
            # Arrival
            try:
                arrive_block = soup.select(".flightItem_titleLeft .flightItem_titleTime")[1]
                flight_data["arrival"]["time"] = arrive_block.select_one("strong").text.strip()
                arrive_info = arrive_block.select_one("span").text.strip()
                if "|" in arrive_info:
                    arrive_date, arrive_city = arrive_info.split("|")
                    flight_data["arrival"]["date"] = arrive_date.strip()
                    flight_data["arrival"]["city"] = arrive_city.strip()
            except:
                pass
            
            # Price
            price_el = soup.select_one(".minPrice")
            if price_el:
                flight_data["price"] = price_el.text.strip()
                flight_data["status"] = "AVAILABLE"
            
            return flight_data
        except:
            return None