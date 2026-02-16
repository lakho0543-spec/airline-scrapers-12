#!/usr/bin/env python3
"""
Test any single airline
"""

import sys
from airline_scrapers import AIRLINE_CONFIGS, scrape_airline

if len(sys.argv) < 2:
    print("Usage: python test_airline.py <airline_key>")
    print(f"Available: {', '.join(AIRLINE_CONFIGS.keys())}")
    sys.exit(1)

airline = sys.argv[1]
if airline not in AIRLINE_CONFIGS:
    print(f"Airline '{airline}' not found")
    sys.exit(1)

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
if result.get("success"):
    print(" SUCCESS!")
    if result.get("data") and "departure" in result["data"]:
        print(f"Found {len(result['data']['departure'])} flights")
else:
    print(" FAILED")
    print(f"Error: {result.get('error')}")
print("="*60)