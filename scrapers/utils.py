import re
import random
import time
from datetime import datetime

def extract_airport_code(text):
    """Extract IATA code from text like 'Lagos (LOS)'"""
    match = re.findall(r"\(([^)]+)\)", text)
    if match:
        return match[-1].upper()
    return ""

def wait(min_time=1, max_time=2):
    """Random wait to avoid detection"""
    time.sleep(random.uniform(min_time, max_time))

def get_day_of_week(date_string):
    """Convert date like '30 Sep 2025' to 'Tue'"""
    try:
        date_obj = datetime.strptime(date_string, '%d %b %Y')
        return date_obj.strftime('%a')
    except:
        return "Sun"

def extract_city_name(full_city_name):
    """Extract main city name from airport code string"""
    city_map = {
        'abuja': 'Abuja', 'lagos': 'Lagos', 'kano': 'Kano',
        'port harcourt': 'Port Harcourt', 'benin': 'Benin City',
        'owerri': 'Owerri', 'uyo': 'Uyo', 'calabar': 'Calabar',
        'enugu': 'Enugu', 'asaba': 'Asaba', 'ilorin': 'Ilorin',
        'akure': 'Akure', 'jos': 'Jos', 'warri': 'Warri',
        'sokoto': 'Sokoto', 'maiduguri': 'Maiduguri', 'yola': 'Yola',
        'ibadan': 'Ibadan', 'sagamu': 'Sagamu', 'kaduna': 'Kaduna',
        'markurdi': 'Markurdi', 'gombe': 'Gombe'
    }
    
    city_lower = full_city_name.lower()
    for key, value in city_map.items():
        if key in city_lower:
            return value
    return full_city_name.split('(')[0].strip()

def format_date_videcom(date_str):
    """Convert 'dd MMM yyyy' to 'dd-MMM-yyyy' for Videcom"""
    try:
        parts = date_str.split()
        if len(parts) == 3:
            return f"{parts[0]}-{parts[1]}-{parts[2]}"
        return date_str
    except:
        return date_str