import time

class CloudflareHandler:
    """Handle Cloudflare challenges by waiting - FINAL VERSION"""
    
    def __init__(self, api_key: str = None):
        print(f" Cloudflare Handler initialized")
        
    def handle_protection(self, driver, max_wait: int = 90) -> bool:
        """
        Wait for Cloudflare challenge to complete automatically
        Returns True when challenge is passed
        """
        print("[WAIT] Cloudflare challenge detected. Waiting for resolution...")
        print("[WAIT] DO NOT CLOSE THE BROWSER - This may take 30-60 seconds")
        
        start_time = time.time()
        last_title = ""
        
        while time.time() - start_time < max_wait:
            try:
                current_title = driver.title.lower()
                current_url = driver.current_url
                
                # Check if we passed the challenge
                if "just a moment" not in current_title:
                    elapsed = int(time.time() - start_time)
                    print(f"\n Cloudflare passed after {elapsed} seconds!")
                    print(f" Page title: {driver.title}")
                    return True
                
                # Print progress every 5 seconds
                elapsed = int(time.time() - start_time)
                if elapsed % 5 == 0 and current_title != last_title:
                    print(f"[WAIT] Still waiting... ({elapsed}s) - Current: {current_title[:30]}")
                    last_title = current_title
                
                time.sleep(1)
                
            except Exception as e:
                print(f"\n Browser connection issue: {e}")
                time.sleep(2)
        
        print(f"\n Cloudflare timeout after {max_wait} seconds")
        return False