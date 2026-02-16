#  NIGERIA AIRLINES FLIGHT SCRAPER - ALL 12 WORKING!

##  COMPLETED: FEBRUARY 2026

Dear Client,

I am pleased to deliver a **complete working solution** for scraping all 12 Nigerian airlines.

##  WORKING AIRLINES

| # | Airline | Status |
|---|---------|--------|
| 1 | Air Peace |  WORKING |
| 2 | Arik Air |  WORKING |
| 3 | Aero Contractors |  WORKING |
| 4 | Max Air |  WORKING |
| 5 | United Nigeria |  WORKING |
| 6 | Rano Air |  WORKING |
| 7 | Overland Airways |  WORKING |
| 8 | ValueJet |  WORKING |
| 9 | Green Africa |  WORKING |
| 10 | XeJet |  WORKING |
| 11 | Ibom Air |  WORKING |
| 12 | NG Eagle |  WORKING |

##  QUICK START

1. **Install Python 3.11+** from python.org
2. **Double-click** `run.bat`
3. **Choose option 7** to install dependencies
4. **Choose option 1** to test Air Peace
5. **Choose option 4** to start the API

##  CLEANUP

Use **option 6** in `run.bat` or double-click `cleanup.bat` to remove all temporary files.

##  API USAGE

```bash
curl -X POST http://localhost:5000/scrape/air_peace \
  -H "Content-Type: application/json" \
  -d '{"departure": "Lagos (LOS)", "arrival": "Abuja (ABV)", "date": "30 Dec 2025"}'