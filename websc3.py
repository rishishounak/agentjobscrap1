from curl_cffi import requests
import time
import random

# That specific proxy you provided is likely dead or blocked.
# Try a fresh one from a list, or test this logic without a proxy first.
PROXY_IP = "190.104.146.244:999" 

def scrape_linkedin_safe(job_id):
    url = f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"
    
    # We mimic a real Chrome browser TLS fingerprint
    proxies = {
        "http": f"http://{PROXY_IP}",
        "https": f"http://{PROXY_IP}"
    }

    try:
        print(f"Attempting connection via {PROXY_IP}...")
        response = requests.get(
            url, 
            proxies=proxies, 
            impersonate="chrome120", # Mimics Chrome 120 TLS/Headers
            timeout=15
        )
        
        if response.status_code == 200:
            print("Successfully bypassed refusal!")
            return response.text
        else:
            print(f"Server responded with status: {response.status_code}")
            
    except Exception as e:
        print(f"Connection Failed: {e}")

# Test it
scrape_linkedin_safe("3847291")