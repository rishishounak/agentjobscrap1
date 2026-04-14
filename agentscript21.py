import json
import os
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.vectorstores import FAISS
from langchain.schema import Document
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate

# 1. SETUP: Add your OpenAI API Key here
os.environ["OPENAI_API_KEY"] = "your-api-key-here"

def create_job_agent(json_file):
    # Load the JSON data
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            jobs = json.load(f)
    except FileNotFoundError:
        print(f"Error: {json_file} not found. Run the scraper first.")
        return

    # 2. PRE-PROCESSING: Convert JSON entries into LangChain Documents
    documents = []
    for job in jobs:
        # We combine metadata into the page content so the AI can "read" it all
        content = (
            f"Job Title: {job['title']}\n"
            f"Posted Date: {job['date_posted']}\n"
            f"Job ID: {job['job_id']}\n"
            f"Description: {job['full_description']}"
        )
        # Store metadata for easy retrieval
        metadata = {"job_id": job['job_id'], "date": job['date_posted']}
        documents.append(Document(page_content=content, metadata=metadata))

    # 3. VECTOR STORE: Create a searchable index of the job descriptions
    embeddings = OpenAIEmbeddings()
    vectorstore = FAISS.from_documents(documents, embeddings)
    
    # 4. AGENT LOGIC: Define the prompt template
    template = """
    You are a professional Career Assistant. Use the following job postings to answer the user's request.
    
    When a user provides their skills:
    1. Identify which job postings match those skills.
    2. For every match, list the 'Job Title', the 'Posted Date', and specifically extract the 'Required Skills' mentioned in that job description.
    3. If no jobs match, suggest what skills are missing.

    Context: {context}
    User Skills: {question}
    
    Answer:"""
    
    QA_PROMPT = PromptTemplate(
        template=template, input_variables=["context", "question"]
    )

    # Create the Retrieval Chain
    llm = ChatOpenAI(model_name="gpt-3.5-turbo", temperature=0)
    qa_chain = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=vectorstore.as_retriever(search_kwargs={"k": 3}), # Top 3 matches
        chain_type_kwargs={"prompt": QA_PROMPT}
    )
    
    return qa_chain

# --- EXECUTION ---
if __name__ == "__main__":
    # Path to the JSON file created by your scraper
    json_path = "linkedin_full_data.json"
    
    # Initialize the Agent
    job_matcher = create_job_agent(json_path)
    
    if job_matcher:
        print("\n--- Job Matching Agent Ready ---")
        user_skills = input("Enter your skills (e.g., Python, Computer Vision, PyTorch): ")
        
        print("\nSearching for matches...\n")
        response = job_matcher.invoke(user_skills)
        
        print(response["result"])