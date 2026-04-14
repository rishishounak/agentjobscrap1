import httpx
import time
import random
from fake_useragent import UserAgent

ua = UserAgent()

# Your specific proxy details
PROXY_IP = "190.104.146.244"
PROXY_PORT = "999"
# Format: protocol://ip:port
# Note: Most libraries use http:// as the handler even for https proxies
MY_PROXY = f"http://{PROXY_IP}:{PROXY_PORT}"

def scrape_linkedin(job_id):
    url = f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"
    
    headers = {
        "User-Agent": ua.random,
        "Accept-Language": "en-US,en;q=0.9",
    }

    try:
        # Increased timeout to 30.0 seconds
        with httpx.Client(proxy=MY_PROXY, headers=headers, http2=True, timeout=30.0) as client:
            print(f"Connecting via proxy: {MY_PROXY}...")
            response = client.get(url)
            # ... rest of your code
    except httpx.ConnectTimeout:
        print(f"❌ Connection Timed Out: The proxy {PROXY_IP} is too slow or offline.")
    except httpx.ReadTimeout:
        print(f"❌ Read Timed Out: Connected to proxy, but it didn't send data back.")

    try:
        # We pass your proxy to the 'proxy' argument
        # We use http2=True because LinkedIn prefers it
        with httpx.Client(proxy=MY_PROXY, headers=headers, http2=True, timeout=15.0) as client:
            print(f"Connecting via proxy: {MY_PROXY}...")
            response = client.get(url)
            
            if response.status_code == 200:
                print("Success!")
                return response.text
            else:
                print(f"Failed with status: {response.status_code}")
                
    except httpx.ProxyError:
        print("Proxy Error: The proxy is likely down or rejecting the connection.")
    except Exception as e:
        print(f"Error: {e}")

# Run the test
scrape_linkedin("3847291")