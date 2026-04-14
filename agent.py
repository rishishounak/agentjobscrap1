# import json
# import time
# import random
# from typing import TypedDict, Annotated, List
# from curl_cffi import requests
# from bs4 import BeautifulSoup
# from langgraph.graph import StateGraph, START, END
# from langchain_openai import ChatOpenAI
# from langchain_core.tools import tool
# from langchain_core.messages import BaseMessage, HumanMessage

# # --- THE SCRAPER TOOL ---
# @tool
# def scrape_linkedin_jobs(keyword: str, location: str = "India", num_jobs: int = 3):
#     """
#     Searches LinkedIn for jobs and returns full descriptions, titles, and dates.
#     Use this when the user asks for job market data or specific job roles.
#     """
#     search_url = f"https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search?keywords={keyword}&location={location}"
#     headers = {"Accept": "*/*", "Referer": "https://www.google.com/"}
#     scraped_jobs = []

#     try:
#         res = requests.get(search_url, headers=headers, impersonate="chrome120", timeout=25)
#         if res.status_code != 200: return "Failed to reach LinkedIn."

#         soup = BeautifulSoup(res.text, 'html.parser')
#         job_cards = soup.find_all('li')

#         for i, card in enumerate(job_cards[:num_jobs]):
#             job_id_tag = card.find('div', {'data-entity-urn': True})
#             if not job_id_tag: continue
#             job_id = job_id_tag['data-entity-urn'].split(':')[-1]
            
#             detail_url = f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job_id}"
#             detail_res = requests.get(detail_url, headers=headers, impersonate="chrome120", timeout=20)
            
#             if detail_res.status_code == 200:
#                 d_soup = BeautifulSoup(detail_res.text, 'html.parser')
#                 title = d_soup.find('h2', class_='top-card-layout__title')
#                 date_tag = d_soup.find('span', class_='topcard__flavor--metadata')
#                 desc_div = d_soup.find('div', class_='description__text')
                
#                 full_description = desc_div.get_text(separator="\n", strip=True) if desc_div else "N/A"
#                 scraped_jobs.append({
#                     "title": title.text.strip() if title else "N/A",
#                     "date_posted": date_tag.text.strip() if date_tag else "N/A",
#                     "description": full_description[:500] + "..." # Truncate for LLM context
#                 })
#             time.sleep(random.uniform(2, 4))
        
#         # Save locally as a backup
#         with open("linkedin_full_data.json", 'w') as f:
#             json.dump(scraped_jobs, f, indent=4)
            
#         return scraped_jobs
#     except Exception as e:
#         return f"Error occurred: {e}"

# # --- THE GRAPH STATE ---
# class AgentState(TypedDict):
#     messages: Annotated[List[BaseMessage], "The conversation history"]

# # --- NODES ---
# def call_model(state: AgentState):
#     llm = ChatOpenAI(model="gpt-4o").bind_tools([scrape_linkedin_jobs])
#     response = llm.invoke(state["messages"])
#     return {"messages": [response]}

# def call_tool(state: AgentState):
#     # This node executes the scraper if the LLM requested it
#     last_message = state["messages"][-1]
#     tool_call = last_message.tool_calls[0]
#     result = scrape_linkedin_jobs.invoke(tool_call["args"])
#     return {"messages": [HumanMessage(content=str(result))]}

# # --- CONSTRUCT THE GRAPH ---
# workflow = StateGraph(AgentState)
# workflow.add_node("agent", call_model)
# workflow.add_node("tools", call_tool)

# workflow.add_edge(START, "agent")
# # Simplified logic: If tool called, go to tools, then back to agent to summarize
# workflow.add_edge("tools", "agent")
# workflow.add_edge("agent", END)

# # Export the graph for LangSmith/LangGraph Cloud
# app = workflow.compile()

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
from langchain_core.messages import BaseMessage, HumanMessage
from langgraph.prebuilt import ToolNode
from langchain_groq import ChatGroq

# --- INITIALIZE ENVIRONMENT ---
load_dotenv() # This looks for a .env file and loads variables into os.environ

# --- THE SCRAPER TOOL ---
@tool
def scrape_linkedin_jobs(keyword: str, location: str = "India", num_jobs: int = 3):
    """
    Searches LinkedIn for jobs and returns full descriptions, titles, and dates.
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
    # Fetching the key from environment variables loaded by dotenv
    api_key = os.getenv("GROQ_API_KEY")
    
    if not api_key:
        raise ValueError("GROQ_API_KEY not found. Ensure it is set in your .env file.")

    llm = ChatGroq(
        model="llama-3.3-70b-versatile", 
        temperature=0,
        groq_api_key=api_key 
    ).bind_tools([scrape_linkedin_jobs])
    
    response = llm.invoke(state["messages"])
    return {"messages": [response]}

tool_node = ToolNode([scrape_linkedin_jobs])

# --- ROUTER LOGIC ---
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