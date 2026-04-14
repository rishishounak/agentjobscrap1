import json
import time
import random
import os
from typing import TypedDict, Annotated, List, Literal

from dotenv import load_dotenv
from curl_cffi import requests
from bs4 import BeautifulSoup
from langgraph.graph import StateGraph, START, END
from langchain_core.tools import tool
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langgraph.prebuilt import ToolNode
from langchain_groq import ChatGroq

# --- INITIALIZE ENVIRONMENT ---
load_dotenv() 

# --- THE SCRAPER TOOL ---
@tool
def scrape_linkedin_jobs(keyword: str, location: str = "India", num_jobs: int = 3):
    """
    Searches LinkedIn for jobs and returns company name, titles, locations, and dates.
    """
    search_url = f"https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords={keyword}&location={location}"
    headers = {"Accept": "*/*", "Referer": "https://www.google.com/"}
    scraped_jobs = []

    try:
        res = requests.get(search_url, headers=headers, impersonate="chrome120", timeout=25)
        if res.status_code != 200: return "Failed to reach LinkedIn."

        soup = BeautifulSoup(res.text, 'html.parser')
        job_cards = soup.find_all('li')

        for i, card in enumerate(job_cards[:num_jobs]):
            job_id_tag = card.find('div', {'data-entity-urn': True})
            if not job_id_tag: continue
            job_id = job_id_tag['data-entity-urn'].split(':')[-1]
            
            # Extract Company Name & Location from the initial card
            company_tag = card.find('h4', class_='base-search-card__subtitle')
            loc_tag = card.find('span', class_='job-search-card__location')
            
            company_name = company_tag.text.strip() if company_tag else "N/A"
            job_location = loc_tag.text.strip() if loc_tag else location

            detail_url = f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"
            detail_res = requests.get(detail_url, headers=headers, impersonate="chrome120", timeout=20)
            
            if detail_res.status_code == 200:
                d_soup = BeautifulSoup(detail_res.text, 'html.parser')
                title = d_soup.find('h2', class_='top-card-layout__title')
                date_tag = d_soup.find('span', class_='topcard__flavor--metadata')
                desc_div = d_soup.find('div', class_='description__text')
                
                scraped_jobs.append({
                    "company": company_name,
                    "title": title.text.strip() if title else "N/A",
                    "location": job_location,
                    "date_posted": date_tag.text.strip() if date_tag else "N/A",
                    "description": (desc_div.get_text(separator="\n", strip=True)[:500] + "...") if desc_div else "N/A"
                })
            time.sleep(random.uniform(2, 4))
        
        with open("linkedin_full_data.json", 'w') as f:
            json.dump(scraped_jobs, f, indent=4)
            
        return scraped_jobs
    except Exception as e:
        return f"Error occurred: {e}"

# --- THE GRAPH STATE ---
class AgentState(TypedDict):
    messages: Annotated[List[BaseMessage], lambda x, y: x + y]

# --- NODES ---
def call_model(state: AgentState):
    api_key = os.getenv("GROQ_API_KEY")
    
    # SYSTEM PROMPT: Forces inclusion of Company, Location, and Date
    system_prompt = SystemMessage(content=(
        "You are a job search assistant. For every job result, you MUST provide: "
        "1. Company Name\n2. Job Title\n3. Location\n4. Date of Posting.\n"
        "Format your answer as a clean list."
    ))
    
    messages = [system_prompt] + state["messages"]

    llm = ChatGroq(
        model="llama-3.3-70b-versatile", 
        temperature=0,
        groq_api_key=api_key 
    ).bind_tools([scrape_linkedin_jobs])
    
    response = llm.invoke(messages)
    return {"messages": [response]}

tool_node = ToolNode([scrape_linkedin_jobs])

def should_continue(state: AgentState) -> Literal["tools", END]:
    last_message = state["messages"][-1]
    return "tools" if last_message.tool_calls else END

# --- CONSTRUCT THE GRAPH ---
workflow = StateGraph(AgentState)
workflow.add_node("agent", call_model)
workflow.add_node("tools", tool_node)

workflow.add_edge(START, "agent")
workflow.add_conditional_edges("agent", should_continue)
workflow.add_edge("tools", "agent")

app = workflow.compile()

# --- RUN ---
if __name__ == "__main__":
    result = app.invoke({"messages": [HumanMessage(content="Find 2 Software Engineer jobs in Pune")]})
    print(result["messages"][-1].content)