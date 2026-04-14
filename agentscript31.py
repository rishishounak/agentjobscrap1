import json
import os
import time
import random
# 1. Update your imports
from langchain_openai import ChatOpenAI
from langchain.agents.agent_executor import AgentExecutor
from langchain.agents import create_openai_tools_agent # Change functions to tools
from langchain.tools import tool
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder

# 2. Update the agent creation line in your run_job_search_agent function:
# Replace: agent = create_openai_functions_agent(llm, tools, prompt)
# With:
# agent = create_openai_tools_agent(llm, tools, prompt)
from curl_cffi import requests
from bs4 import BeautifulSoup
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain.tools import tool
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder

# 1. SETUP API KEY
os.environ["OPENAI_API_KEY"] = ""

# --- THE SCRAPER TOOL ---
@tool
def fetch_live_linkedin_jobs(keyword: str):
    """
    Scrapes the latest job postings from LinkedIn India based on a keyword.
    Returns a JSON string of job titles, IDs, dates, and full descriptions.
    """
    location = "India"
    search_url = f"https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords={keyword}&location={location}"
    headers = {"Accept": "*/*", "Accept-Language": "en-US,en;q=0.9", "Referer": "https://www.google.com/"}
    
    scraped_jobs = []
    try:
        # Search for jobs
        res = requests.get(search_url, headers=headers, impersonate="chrome120", timeout=25)
        if res.status_code != 200: return "Failed to reach LinkedIn search."

        soup = BeautifulSoup(res.text, 'html.parser')
        job_cards = soup.find_all('li')

        # Limit to 3 for speed and to avoid bans during live execution
        for card in job_cards[:3]:
            job_id_tag = card.find('div', {'data-entity-urn': True})
            if not job_id_tag: continue
            job_id = job_id_tag['data-entity-urn'].split(':')[-1]
            
            # Fetch details
            detail_url = f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"
            detail_res = requests.get(detail_url, headers=headers, impersonate="chrome120", timeout=20)
            
            if detail_res.status_code == 200:
                d_soup = BeautifulSoup(detail_res.text, 'html.parser')
                title = d_soup.find('h2', class_='top-card-layout__title')
                date_tag = d_soup.find('span', class_='topcard__flavor--metadata')
                desc_div = d_soup.find('div', class_='description__text')
                
                scraped_jobs.append({
                    "job_id": job_id,
                    "title": title.text.strip() if title else "N/A",
                    "date_posted": date_tag.text.strip() if date_tag else "N/A",
                    "full_description": desc_div.get_text(separator="\n", strip=True) if desc_div else "N/A"
                })
            time.sleep(random.uniform(2, 4)) # Short delay for live agent

        return json.dumps(scraped_jobs)
    except Exception as e:
        return f"Error during scraping: {str(e)}"

# --- THE AGENT SETUP ---
def run_job_search_agent():
    llm = ChatOpenAI(model="gpt-3.5-turbo-0125", temperature=0)
    
    tools = [fetch_live_linkedin_jobs]
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a career expert in India. When a user provides skills, use the fetch_live_linkedin_jobs tool to find relevant jobs. "
                   "Then, analyze the job descriptions to extract the posting date and a specific list of skills mentioned. "
                   "Compare them with the user's skills and present the best matches."),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    agent = create_openai_tools_agent(llm, tools, prompt)
    agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)

    print("\n--- AI Job Scraper Agent (India) ---")
    user_skills = input("Enter your skills to start live search: ")
    
    # The agent will now automatically call the scraper tool
    response = agent_executor.invoke({"input": f"I have these skills: {user_skills}. Find me relevant jobs in India."})
    print("\nFinal Result:\n", response["output"])

if __name__ == "__main__":
    run_job_search_agent()