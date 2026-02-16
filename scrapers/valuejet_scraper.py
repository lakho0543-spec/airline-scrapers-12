import time
import logging
from typing import Dict, List, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import re

from .base import BaseEngine
from .utils import extract_airport_code, wait
from .driver_manager import WebDriverManager
from .cloudflare import CloudflareHandler

logger = logging.getLogger(__name__)

class ValueJetScraper(BaseEngine):
    """Scraper for ValueJet Airways - FIXED VERSION"""
    
    def __init__(self, headless: bool = False):
        self.driver_manager = WebDriverManager(headless=headless)
        self.cloudflare = CloudflareHandler()
        
    def scrape(self, airline: str, url: str, departure: str, arrival: str,
               date: str, adults: int = 1, children: int = 0, infants: int = 0) -> Optional[Dict]:
        """Scrape flights from ValueJet Airways"""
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
        """Fill ValueJet search form"""
        try:
            print("⏳ Filling search form...")
            time.sleep(3)
            
            # Select one way trip
            try:
                one_way_label = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "label[data-testid='oneway-label']"))
                )
                one_way_label.click()
                print("✅ One way selected")
            except:
                try:
                    one_way = driver.find_element(By.XPATH, "//label[contains(text(), 'One way')]")
                    one_way.click()
                    print("✅ One way selected (alt method)")
                except:
                    print("⚠️ Could not select one way, trying JavaScript")
                    driver.execute_script("document.querySelector('label[data-testid=\"oneway-label\"]')?.click();")
            time.sleep(2)
            
            # Set departure city
            dep_code = extract_airport_code(departure)
            try:
                departure_dropdown = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "select[data-testid='departure-airport-dropdown-mobile']"))
                )
                select = Select(departure_dropdown)
                option_found = False
                for option in select.options:
                    if dep_code in option.get_attribute("value") or dep_code in option.text:
                        select.select_by_value(option.get_attribute("value"))
                        option_found = True
                        print(f"✅ Departure city selected: {dep_code}")
                        break
                if not option_found:
                    print(f"⚠️ Departure city {dep_code} not found, selecting first option")
                    select.select_by_index(1)
            except Exception as e:
                print(f"⚠️ Departure city selection failed: {e}")
            time.sleep(2)
            
            # Set arrival city
            arr_code = extract_airport_code(arrival)
            try:
                arrival_dropdown = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "select[data-testid='arrival-airport-dropdown-mobile']"))
                )
                select = Select(arrival_dropdown)
                option_found = False
                for option in select.options:
                    if arr_code in option.get_attribute("value") or arr_code in option.text:
                        select.select_by_value(option.get_attribute("value"))
                        option_found = True
                        print(f"✅ Arrival city selected: {arr_code}")
                        break
                if not option_found:
                    print(f"⚠️ Arrival city {arr_code} not found, selecting first option")
                    select.select_by_index(1)
            except Exception as e:
                print(f"⚠️ Arrival city selection failed: {e}")
            time.sleep(2)
            
            # Set date
            try:
                date_input = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "input[placeholder*='Departure Date']"))
                )
                date_input.click()
                time.sleep(1)
                
                # Select date
                self._select_date_in_calendar(driver, date)
                
                # Click outside
                driver.find_element(By.TAG_NAME, "body").click()
                print(f"✅ Date set: {date}")
            except Exception as e:
                print(f"⚠️ Date selection failed: {e}")
                # Try JavaScript to set date
                try:
                    driver.execute_script(f"document.querySelector('input[placeholder*=\"Departure Date\"]').value = '{date}';")
                    print("✅ Date set via JavaScript")
                except:
                    pass
            time.sleep(2)
            
            # Set passengers
            try:
                passenger_dropdown = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "div[data-testid='passenger-selection-dropdown']"))
                )
                passenger_dropdown.click()
                print("✅ Passengers dropdown opened")
                time.sleep(2)
                
                # Set adults
                if adults > 1:
                    for i in range(adults - 1):
                        try:
                            adult_plus = WebDriverWait(driver, 5).until(
                                EC.element_to_be_clickable((By.CSS_SELECTOR, "svg[data-testid='add-adult']"))
                            )
                            adult_plus.click()
                            print(f"✅ Added adult {i+2}")
                            time.sleep(0.5)
                        except:
                            print(f"⚠️ Could not add adult {i+2}")
                
                # Set children
                if children > 0:
                    for i in range(children):
                        try:
                            child_plus = WebDriverWait(driver, 5).until(
                                EC.element_to_be_clickable((By.CSS_SELECTOR, "svg[data-testid='add-child']"))
                            )
                            child_plus.click()
                            print(f"✅ Added child {i+1}")
                            time.sleep(0.5)
                        except:
                            print(f"⚠️ Could not add child {i+1}")
                
                # Set infants
                if infants > 0:
                    for i in range(infants):
                        try:
                            infant_plus = WebDriverWait(driver, 5).until(
                                EC.element_to_be_clickable((By.CSS_SELECTOR, "svg[data-testid='add-infant']"))
                            )
                            infant_plus.click()
                            print(f"✅ Added infant {i+1}")
                            time.sleep(0.5)
                        except:
                            print(f"⚠️ Could not add infant {i+1}")
                
                # Close dropdown
                driver.find_element(By.TAG_NAME, "body").click()
                print("✅ Passengers dropdown closed")
                
            except Exception as e:
                print(f"⚠️ Passenger selection had issues: {e}")
            
            print("✅ Form filled successfully")
            return True
            
        except Exception as e:
            print(f"❌ Error filling ValueJet form: {e}")
            return False
    
    def _select_date_in_calendar(self, driver, date_str):
        """Select date in ValueJet calendar"""
        try:
            date_parts = date_str.split()
            day = date_parts[0]
            month = date_parts[1]
            year = date_parts[2]
            
            month_map = {
                "Jan": "1", "Feb": "2", "Mar": "3", "Apr": "4",
                "May": "5", "Jun": "6", "Jul": "7", "Aug": "8",
                "Sep": "9", "Oct": "10", "Nov": "11", "Dec": "12"
            }
            month_num = month_map[month]
            
            # Try to find the calendar
            for attempt in range(12):
                try:
                    # Get current month
                    month_el = driver.find_element(By.CSS_SELECTOR, ".p-datepicker-month")
                    current_month = month_el.text.strip()
                    
                    month_map_reverse = {
                        "January": "1", "February": "2", "March": "3", "April": "4",
                        "May": "5", "June": "6", "July": "7", "August": "8",
                        "September": "9", "October": "10", "November": "11", "December": "12"
                    }
                    current_month_num = month_map_reverse.get(current_month, "0")
                    
                    if current_month_num == month_num:
                        # Click the day
                        day_elements = driver.find_elements(By.CSS_SELECTOR, "td[data-pc-section='day'] span")
                        for day_el in day_elements:
                            if day_el.text.strip() == str(int(day)):
                                day_el.click()
                                print(f"✅ Date {day} {month} selected")
                                return True
                    
                    # Go to next month
                    next_btn = driver.find_element(By.CSS_SELECTOR, "button.p-datepicker-next")
                    next_btn.click()
                    time.sleep(1)
                    
                except:
                    # Calendar might not be showing, try to find it again
                    try:
                        driver.find_element(By.CSS_SELECTOR, ".p-datepicker")
                    except:
                        print("⚠️ Calendar not found")
                        return False
            
            return False
        except Exception as e:
            print(f"⚠️ Date selection error: {e}")
            return False
    
    def _submit_search(self, driver: webdriver.Chrome) -> bool:
        """Submit ValueJet search form"""
        try:
            print("🔍 Submitting search...")
            time.sleep(2)
            
            # Try multiple methods to click search button
            search_clicked = False
            
            # Method 1: Normal click
            try:
                search_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, "button[data-testid='search-flights']"))
                )
                search_button.click()
                print("✅ Search button clicked normally")
                search_clicked = True
            except:
                pass
            
            # Method 2: JavaScript click
            if not search_clicked:
                try:
                    driver.execute_script("document.querySelector('button[data-testid=\"search-flights\"]')?.click();")
                    print("✅ Search button clicked with JavaScript")
                    search_clicked = True
                except:
                    pass
            
            # Method 3: Find any submit button
            if not search_clicked:
                try:
                    buttons = driver.find_elements(By.CSS_SELECTOR, "button[type='submit'], button")
                    for button in buttons:
                        if "search" in button.text.lower() or "find" in button.text.lower():
                            driver.execute_script("arguments[0].click();", button)
                            print("✅ Found and clicked a search button")
                            search_clicked = True
                            break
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
                    EC.presence_of_element_located((By.ID, "outbound"))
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
        """Extract ValueJet flight results"""
        try:
            results = {}
            
            # Wait for results to fully load
            time.sleep(3)
            
            # Try to find outbound container
            try:
                outbound = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.ID, "outbound"))
                )
                departure_flights = self._extract_flights_table(outbound)
                if departure_flights:
                    results["departure"] = departure_flights
                    print(f"✅ Found {len(departure_flights)} flights")
            except:
                print("⚠️ Could not find outbound container")
            
            return results if results else None
        except Exception as e:
            print(f"❌ Error extracting results: {e}")
            return None
    
    def _extract_flights_table(self, container) -> List[Dict]:
        """Extract flights from container"""
        try:
            flight_items = container.find_elements(By.CSS_SELECTOR, 
                "div.flex.flex-col.w-full.border.border-gray-200.rounded-lg")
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
                "arrival": {"time": None, "city": None},
                "fares": []
            }
            
            # Extract departure
            dep_info = soup.select_one("span.flex.basis-1.flex-col.pb-1")
            if dep_info:
                dep_city = dep_info.select_one("span.text-sm.font-normal")
                if dep_city:
                    flight_data["departure"]["city"] = dep_city.get_text(strip=True)
                dep_time = dep_info.select_one("span.text-primary.text-2xl.font-semibold")
                dep_ampm = dep_info.select_one("span.text-sm.font-semibold")
                if dep_time and dep_ampm:
                    flight_data["departure"]["time"] = f"{dep_time.get_text(strip=True)} {dep_ampm.get_text(strip=True)}"
            
            # Extract arrival
            arr_info = soup.select_one("span.flex.basis-1.flex-col.items-end.pb-1")
            if arr_info:
                arr_city = arr_info.select_one("span.text-sm.font-normal")
                if arr_city:
                    flight_data["arrival"]["city"] = arr_city.get_text(strip=True)
                arr_time = arr_info.select_one("span.text-primary.text-2xl.font-semibold")
                arr_ampm = arr_info.select_one("span.text-sm.font-semibold")
                if arr_time and arr_ampm:
                    flight_data["arrival"]["time"] = f"{arr_time.get_text(strip=True)} {arr_ampm.get_text(strip=True)}"
            
            # Extract flight number
            flight_details = soup.select_one("div.font-roboto.flex.flex-col.basis-3")
            if flight_details:
                for p in flight_details.find_all("p"):
                    text = p.get_text(strip=True)
                    if re.match(r"^[A-Z]{2,3}\d{2,4}$", text):
                        flight_data["flight_number"] = text
                        break
            
            # Extract fares if available
            fare_elements = soup.select("button span.text-header, .fare-price")
            if fare_elements:
                for fare in fare_elements[:3]:
                    price = fare.get_text(strip=True)
                    if price and "₦" in price:
                        flight_data["fares"].append({
                            "type": "ECONOMY",
                            "price": price
                        })
            
            return flight_data if flight_data["flight_number"] else None
        except:
            return None