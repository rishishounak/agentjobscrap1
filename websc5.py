from curl_cffi import requests
from bs4 import BeautifulSoup
import time
import random

def scrape_linkedin_jobs(keyword):
    # 1. Using the guest search URL
    url = f"https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords={keyword}"
    
    # 2. Use a rotating User-Agent or a very modern one
    headers = {
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.google.com/",
    }

    # 3. Proxy handling: Using your IP if it's back up, otherwise None
    # Replace with a working residential proxy for high-volume tasks
    proxies = {
        "http": "http://190.104.146.244:999", 
        "https": "http://190.104.146.244:999"
    }

    try:
        print(f"Searching LinkedIn for: {keyword}...")
        
        # We use 'impersonate' to mimic a real Chrome browser handshake
        # This is the key to avoiding 'Connection Refused' errors
        response = requests.get(
            url, 
            headers=headers, 
            impersonate="chrome120", 
            # proxies=proxies,  # Uncomment this when you have a working proxy
            timeout=20
        )

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            jobs = soup.find_all('li')
            
            for job in jobs:
                title = job.find('h3', class_='base-search-card__title')
                company = job.find('h4', class_='base-search-card__subtitle')
                
                if title and company:
                    print(f"Title: {title.text.strip()}")
                    print(f"Company: {company.text.strip()}")
                    print("-" * 20)
            
            if not jobs:
                print("No jobs found. LinkedIn might be showing a CAPTCHA.")
                
        else:
            print(f"Failed. Status: {response.status_code}")
            if response.status_code == 999:
                print("LinkedIn detected the script. Try a different IP/Proxy.")

    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    # Example: Searching for Software Engineer roles
    scrape_linkedin_jobs("Software Engineer")
    
    # 4. Mandatory delay to prevent IP blacklisting
    wait = random.uniform(5.5, 12.3)
    print(f"Sleeping for {wait:.2f}s...")
    time.sleep(wait)