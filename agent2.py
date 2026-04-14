import json
import time
import random
import os
from typing import TypedDict, Annotated, List, Literal

# Import dotenv to load the .env file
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
    Searches LinkedIn for jobs and returns full descriptions, titles, locations, and dates.
    Use this when the user asks for job market data or specific job roles.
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
            
            # --- Capture Location from the Search Card ---
            loc_tag = card.find('span', class_='job-search-card__location')
            job_location = loc_tag.text.strip() if loc_tag else location

            detail_url = f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"
            detail_res = requests.get(detail_url, headers=headers, impersonate="chrome120", timeout=20)
            
            if detail_res.status_code == 200:
                d_soup = BeautifulSoup(detail_res.text, 'html.parser')
                title = d_soup.find('h2', class_='top-card-layout__title')
                date_tag = d_soup.find('span', class_='topcard__flavor--metadata')
                desc_div = d_soup.find('div', class_='description__text')
                
                full_description = desc_div.get_text(separator="\n", strip=True) if desc_div else "N/A"
                
                scraped_jobs.append({
                    "title": title.text.strip() if title else "N/A",
                    "location": job_location,
                    "date_posted": date_tag.text.strip() if date_tag else "N/A",
                    "description": full_description[:500] + "..." 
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
    if not api_key:
        raise ValueError("GROQ_API_KEY not found in .env file.")

    # We add a SystemMessage to the start of the conversation if it's the first turn
    # This forces the model to follow the formatting rule
    system_prompt = SystemMessage(content=(
        "You are a helpful job assistant. Whenever you provide job information, "
        "you MUST explicitly list the 'Location' and 'Date of Posting' for every job found. "
        "Present this information clearly in a bulleted list."
    ))
    
    # Ensure system prompt is always considered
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
    if last_message.tool_calls:
        return "tools"
    return END

# --- CONSTRUCT THE GRAPH ---
workflow = StateGraph(AgentState)
workflow.add_node("agent", call_model)
workflow.add_node("tools", tool_node)

workflow.add_edge(START, "agent")
workflow.add_conditional_edges("agent", should_continue)
workflow.add_edge("tools", "agent")

app = workflow.compile()

# --- TEST EXECUTION ---
if __name__ == "__main__":
    query = "Find me some AI Engineer jobs in Delhi"
    for chunk in app.stream({"messages": [HumanMessage(content=query)]}):
        print(chunk)