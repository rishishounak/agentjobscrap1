import httpx
import time
import random
from fake_useragent import UserAgent

# 1. Configuration: Add your proxy list here
# Use Residential Proxies for LinkedIn; Datacenter IPs are flagged instantly.
PROXIES = [
    "http://user:pass@p.proxyrack.com:10001",
    "http://user:pass@p.proxyrack.com:10002",
    "http://user:pass@p.proxyrack.com:10003",
]

ua = UserAgent()

def get_human_delay():
    """Generates a random delay between 4 and 10 seconds."""
    return random.uniform(4.2, 10.8)

def scrape_linkedin_job(job_id):
    url = f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"
    
    # Rotate IP and User-Agent for every request
    proxy = random.choice(PROXIES)
    headers = {
        "User-Agent": ua.random,
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.google.com/",
    }

    try:
        with httpx.Client(proxy=proxy, headers=headers, http2=True) as client:
            response = client.get(url)
            
            if response.status_code == 200:
                print(f"Successfully scraped Job {job_id}")
                return response.text
            elif response.status_code == 429:
                print("Rate limited! Increasing delay...")
                time.sleep(60) # Cooling off period
            else:
                print(f"Failed: {response.status_code}")
                
    except Exception as e:
        print(f"Connection error: {e}")

# Example Execution
job_ids = ["3847291", "3948572", "3049582"]

for jid in job_ids:
    data = scrape_linkedin_job(jid)
    
    # CRITICAL: Human-like pause
    wait_time = get_human_delay()
    print(f"Waiting {wait_time:.2f} seconds before next request...")
    time.sleep(wait_time)