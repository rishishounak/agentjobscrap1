from curl_cffi import requests
from bs4 import BeautifulSoup
import time
import random
import json

def scrape_india_full_details(keyword, location="India", num_jobs=3):
    search_url = f"https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords={keyword}&location={location}"
    
    headers = {
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.google.com/",
    }

    scraped_jobs = []

    try:
        print(f"🔍 Searching for '{keyword}' in '{location}'...")
        res = requests.get(search_url, headers=headers, impersonate="chrome120", timeout=25)
        
        if res.status_code != 200:
            print(f"❌ Search failed. Status: {res.status_code}")
            return

        soup = BeautifulSoup(res.text, 'html.parser')
        job_cards = soup.find_all('li')

        for i, card in enumerate(job_cards[:num_jobs]):
            # 1. Get Job ID
            job_id_tag = card.find('div', {'data-entity-urn': True})
            if not job_id_tag: continue
            job_id = job_id_tag['data-entity-urn'].split(':')[-1]
            
            # 2. Request the full posting API
            detail_url = f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"
            print(f"📄 [{i+1}/{num_jobs}] Extracting Job ID: {job_id}...")
            
            detail_res = requests.get(detail_url, headers=headers, impersonate="chrome120", timeout=20)
            
            if detail_res.status_code == 200:
                d_soup = BeautifulSoup(detail_res.text, 'html.parser')
                
                # Title & Date
                title = d_soup.find('h2', class_='top-card-layout__title')
                date_tag = d_soup.find('span', class_='topcard__flavor--metadata')
                
                # ENTIRE Job Description
                # LinkedIn wraps the full text in a div with 'description__text'
                desc_div = d_soup.find('div', class_='description__text')
                
                # We use .get_text(separator="\n") to preserve line breaks in the description
                full_description = desc_div.get_text(separator="\n", strip=True) if desc_div else "N/A"

                job_info = {
                    "job_id": job_id,
                    "title": title.text.strip() if title else "N/A",
                    "date_posted": date_tag.text.strip() if date_tag else "N/A",
                    "full_description": full_description
                }
                
                scraped_jobs.append(job_info)
                print(f"✅ Full description saved for: {job_info['title']}")
            
            # Delay to avoid Indian region rate-limiting
            time.sleep(random.uniform(5.0, 10.0))

        # 3. Save to JSON
        filename = "linkedin_full_data.json"
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(scraped_jobs, f, indent=4, ensure_ascii=False)
        
        print(f"\n📂 Completed! Data stored in {filename}")

    except Exception as e:
        print(f"⚠️ Script Error: {e}")

if __name__ == "__main__":
    # Example: Targeting Computer Vision roles in India
    scrape_india_full_details("Computer Vision Engineer", num_jobs=5)