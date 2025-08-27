# 📧 SDR Assistant Flow - CrewAI

Multi-agent project built with **CrewAI Flow** to streamline SDR (Sales Development Representative) tasks.  
The application researches leads, generates outreach email drafts, and provides a **Streamlit frontend** for interaction and visualization.

---

## 📌 Executive Summary
This application uses **CrewAI Flow** to orchestrate two crews:

1. **Research Crew** → investigates each lead and its company.  
2. **Email Crew** → drafts personalized emails combining what was learned about the lead with the company/product knowledge.  

Emails are **not sent automatically** (only generated as drafts).  
Lead data structure is defined with **pydantic** (`lead_types.py`).  

The project includes a workflow plot and can be connected to a CRM in early stages.  
Two configurable tools are used.  

---

## 🚀 Problem & Opportunity
- **Current SDR pain point**: very limited time to research leads and prepare relevant messages. Manual prioritization is slow and inconsistent.  
- **Opportunity**: automate research and first-draft writing to accelerate lead qualification, prioritize contacts, and improve response rates.  

---

## ⚙️ Project Structure

```
sdr_assistant_flow/
│── crews/              # Crew definitions (Research, Email)
│── tools/              # Custom tools
│── lead_types.py       # Lead schema with Pydantic
│── main.py             # Main script
│── README.md           # Project documentation
```

---

## 🔧 Requirements
- Python 3.10+  
- [CrewAI](https://pypi.org/project/crewai/)  
- Pydantic  
- Streamlit  
- OpenAI API key (or another LLM provider)  

Install dependencies:
```bash
pip install -r requirements.txt
```

---

## ▶️ Running the Application

Create a `.env` file in the root folder with your API key:

```env
OPENAI_API_KEY=your_api_key_here
```

Run the app from the terminal:

```bash
python main.py
```

Or launch the **Streamlit frontend** for interactive use:

```bash
streamlit run app.py
```

---

## 📊 Example Usage

**Input:**
```json
{
  "lead": "TechCorp",
  "contact": "Jane Doe - Head of Marketing",
  "goal": "Schedule a meeting to demo AI automation tools"
}
```

**Output:**
- Research summary of the company and lead  
- Draft outreach email (not sent automatically)  
- Workflow visualization in Streamlit  

---

## 👨‍💻 Author
Francisco Moyano Escalera  
Specialist in **Data, AI, and Automation**  
📧 frannmmm419@gmail.com  
🌐 GitHub Profile: [franm419](https://github.com/franm419)  

