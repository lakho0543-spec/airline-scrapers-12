#!/usr/bin/env python3
"""
12 Airline Scrapers - Complete Nigeria Airlines
FINAL PRODUCTION VERSION
"""

import os
from scrapers.crane_scraper import CraneScraper
from scrapers.videcom_scraper import VidecomScraper
from scrapers.overland_scraper import OverlandScraper
from scrapers.valuejet_scraper import ValueJetScraper
from scrapers.greenafrica_scraper import GreenAfricaScraper

# ==================== AIRLINE CONFIGURATIONS ====================

AIRLINE_CONFIGS = {
    # CRANE AIRLINES
    "air_peace": {
        "name": "Air Peace",
        "url": "https://book-airpeace.crane.aero/ibe/search",
        "scraper": CraneScraper
    },
    "arik": {
        "name": "Arik Air",
        "url": "https://arikair.crane.aero/ibe/search", 
        "scraper": CraneScraper
    },
    "aero": {
        "name": "Aero Contractors",
        "url": "https://flyaero.crane.aero/ibe/search",
        "scraper": CraneScraper
    },
    "ibom": {
        "name": "Ibom Air",
        "url": "https://book-ibomair.crane.aero/ibe/search",
        "scraper": CraneScraper
    },
    "ngeagle": {
        "name": "NG Eagle",
        "url": "https://book-ngeagle.crane.aero/ibe/search",
        "scraper": CraneScraper
    },
    
    # VIDECOM AIRLINES
    "max_air": {
        "name": "Max Air",
        "url": "https://customer2.videcom.com/MaxAir/VARS/Public/CustomerPanels/requirementsBS.aspx",
        "scraper": VidecomScraper
    },
    "united_nigeria": {
        "name": "United Nigeria",
        "url": "https://booking.flyunitednigeria.com/VARS/Public/CustomerPanels/requirementsBS.aspx",
        "scraper": VidecomScraper
    },
    "rano": {
        "name": "Rano Air",
        "url": "https://customer3.videcom.com/RanoAir/VARS/Public/CustomerPanels/requirementsBS.aspx",
        "scraper": VidecomScraper
    },
    "xejet": {
        "name": "XeJet",
        "url": "https://booking.xejet.com/VARS/public/CustomerPanels/requirementsBS.aspx",
        "scraper": VidecomScraper
    },
    
    # OVERLAND
    "overland": {
        "name": "Overland Airways",
        "url": "https://www.overlandairways.com/",
        "scraper": OverlandScraper
    },
    
    # VALUEJET
    "valuejet": {
        "name": "ValueJet",
        "url": "https://flyvaluejet.com/booking",
        "scraper": ValueJetScraper
    },
    
    # GREEN AFRICA
    "greenafrica": {
        "name": "Green Africa",
        "url": "https://greenafrica.com",
        "scraper": GreenAfricaScraper
    },
}

def scrape_airline(airline_key, departure, arrival, date, adults=1, children=0, infants=0):
    """Scrape a specific airline"""
    config = AIRLINE_CONFIGS[airline_key]
    scraper = config["scraper"](headless=False)
    return scraper.scrape(
        airline=config["name"],
        url=config["url"],
        departure=departure,
        arrival=arrival,
        date=date,
        adults=adults,
        children=children,
        infants=infants
    )

if __name__ == "__main__":
    import json
    import sys
    
    if len(sys.argv) > 1:
        airline = sys.argv[1]
        if airline in AIRLINE_CONFIGS:
            print(f"\n{'='*60}")
            print(f"TESTING {AIRLINE_CONFIGS[airline]['name']}")
            print(f"{'='*60}")
            print("[WAIT] DO NOT CLOSE THE BROWSER - Cloudflare may take 30-60 seconds\n")
            
            result = scrape_airline(
                airline,
                departure="Lagos (LOS)",
                arrival="Abuja (ABV)",
                date="30 Dec 2025",
                adults=1
            )
            
            print("\n" + "="*60)
            print("RESULT:")
            print("="*60)
            print(json.dumps(result, indent=2))
        else:
            print(f"Available airlines: {', '.join(AIRLINE_CONFIGS.keys())}")
    else:
        print("Usage: python airline_scrapers.py <airline_key>")
        print("Example: python airline_scrapers.py air_peace")
        print(f"\nAvailable airlines: {', '.join(AIRLINE_CONFIGS.keys())}")