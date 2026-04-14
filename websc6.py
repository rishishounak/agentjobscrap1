from curl_cffi import requests
from bs4 import BeautifulSoup
import time
import random
import json

def scrape_linkedin_details(keyword, num_jobs=5,location="India"):
    # 1. Search for jobs to get the IDs
    search_url = f"https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords={keyword}&location={location}"
    
    headers = {
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.google.com/",
    }

    scraped_jobs = []

    try:
        print(f"🔍 Searching for {keyword} jobs...")
        # Use impersonate to bypass TLS fingerprinting
        res = requests.get(search_url, headers=headers, impersonate="chrome120", timeout=20)
        
        if res.status_code != 200:
            print(f"❌ Search failed. Status: {res.status_code}")
            return

        soup = BeautifulSoup(res.text, 'html.parser')
        job_cards = soup.find_all('li')

        for i, card in enumerate(job_cards[:num_jobs]):
            # Extract the Job ID from the card
            job_id_tag = card.find('div', {'data-entity-urn': True})
            if not job_id_tag: continue
            
            job_id = job_id_tag['data-entity-urn'].split(':')[-1]
            
            # 2. Visit the individual Job Page for Description and Date
            detail_url = f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"
            print(f"📄 Scraping details for Job ID: {job_id}...")
            
            detail_res = requests.get(detail_url, headers=headers, impersonate="chrome120", timeout=20)
            
            if detail_res.status_code == 200:
                d_soup = BeautifulSoup(detail_res.text, 'html.parser')
                
                # Extraction logic
                title = d_soup.find('h2', class_='top-card-layout__title')
                desc = d_soup.find('div', class_='description__text')
                post_date = d_soup.find('span', class_='topcard__flavor--metadata')

                job_info = {
                    "job_id": job_id,
                    "title": title.text.strip() if title else "N/A",
                    "post_date": post_date.text.strip() if post_date else "N/A",
                    "description": desc.text.strip()[:500] + "..." if desc else "N/A", # Shortened for JSON readability
                    "full_url": f"https://www.linkedin.com/jobs/view/{job_id}"
                }
                
                scraped_jobs.append(job_info)
                print(f"✅ Saved: {job_info['title']}")
            
            # Human-like delay between job details
            time.sleep(random.uniform(3.5, 7.2))

        # 3. Store in JSON
        with open('jobs_data.json', 'w', encoding='utf-8') as f:
            json.dump(scraped_jobs, f, indent=4, ensure_ascii=False)
        
        print(f"\n📂 Success! {len(scraped_jobs)} jobs saved to jobs_data.json")

    except Exception as e:
        print(f"⚠️ An error occurred: {e}")

if __name__ == "__main__":
    # Example: Search for AI or ML roles
    scrape_linkedin_details("Machine Learning Engineer", num_jobs=3)