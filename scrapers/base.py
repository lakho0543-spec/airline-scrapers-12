import re
import datetime

class BaseEngine:
    """Default Base Engine for all scrapers"""
    
    def extract_text(self, base: str, txt: str):
        t = re.compile("^[A-Za-z]+\\s(?P<extracted>\\(%s\\)$)" % re.escape(txt))
        return t.findall(base)
    
    def extract_iata_code(self, text: str):
        match = re.search(r"\(([A-Z]{3})\)", text)
        return str(match.group(1) if match else None).upper()

    def _parse_datetime(self, date_string: str, form="%d %b %Y"):
        return datetime.datetime.strptime(date_string, form)