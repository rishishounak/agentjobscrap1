import httpx
from bs4 import BeautifulSoup

def scrape_quotes():
    url = "https://quotes.toscrape.com/"
    
    # Simple GET request (no proxy needed for this site)
    response = httpx.get(url)
    
    if response.status_code == 200:
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Each quote is contained in a <div> with class "quote"
        quote_elements = soup.find_all('div', class_='quote')
        
        for el in quote_elements:
            text = el.find('span', class_='text').text
            author = el.find('small', class_='author').text
            tags = [tag.text for tag in el.find_all('a', class_='tag')]
            
            print(f"Quote: {text}")
            print(f"By: {author}")
            print(f"Tags: {', '.join(tags)}")
            print("-" * 30)
    else:
        print(f"Failed to fetch page: {response.status_code}")

if __name__ == "__main__":
    scrape_quotes()