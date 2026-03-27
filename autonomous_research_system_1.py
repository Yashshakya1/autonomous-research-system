#!/usr/bin/env python
# coding: utf-8

# # 🔬 Autonomous Multi-Agent Research System
# ### LangGraph + LLaMA 3.1 + Tavily + arXiv + ChromaDB + PDF Generator
# 
# **Flow:**
# ```
# User Query → Researcher → Analyzer → Writer → Reviewer
#                                           ↓         ↓
#                                     [score<7] → Rewrite (loop)
#                                     [score≥7] → Refiner → PDF ✅
# ```

# In[ ]:


# CELL 1 — Install Libraries
get_ipython().system('pip install langgraph langchain langchain-ollama tavily-python chromadb python-dotenv arxiv fpdf2 requests')


# In[1]:


# CELL 2 — API Keys Load
import os
from dotenv import load_dotenv
load_dotenv(override=True)

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

print("✅ Keys Loaded")
print("Tavily:", TAVILY_API_KEY[:10] if TAVILY_API_KEY else "❌ Missing")


# In[5]:


from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv
import os

load_dotenv(override=True)

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
print("Google API Key:", GOOGLE_API_KEY[:10] if GOOGLE_API_KEY else "❌ Missing")

llama = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0.7
)

def llm(prompt: str) -> str:
    return llama.invoke(prompt).content

# Quick test
print("Testing Gemini...")
print(llm("Say hello in one word"))
print("✅ Gemini Ready!")


# In[20]:


# pip install arxiv


# In[6]:


# CELL 4 — Tools Setup (Tavily + arXiv + ChromaDB)

from tavily import TavilyClient
import arxiv
import chromadb
import re

# --- Tavily Web Search ---
tavily = TavilyClient(api_key=TAVILY_API_KEY)

def web_search(query: str) -> str:
    query = query[:400]  # Tavily limit
    results = tavily.search(query=query, max_results=5)
    output = ""
    for r in results.get("results", []):
        output += f"Title: {r['title']}\nURL: {r['url']}\nContent: {r['content'][:300]}\n\n"
    return output

# --- arXiv Paper Search ---
def arxiv_search(query: str) -> str:
    query = query[:300]
    search = arxiv.Search(
        query=query,
        max_results=5,
        sort_by=arxiv.SortCriterion.Relevance
    )
    output = ""
    for paper in search.results():
        output += f"Title: {paper.title}\nAuthors: {', '.join(str(a) for a in paper.authors[:3])}\nSummary: {paper.summary[:300]}\nURL: {paper.entry_id}\n\n"
    return output

# --- ChromaDB Memory ---
chroma_client = chromadb.Client()
try:
    memory = chroma_client.create_collection("research_memory")
except:
    chroma_client.delete_collection("research_memory")
    memory = chroma_client.create_collection("research_memory")

def save_memory(key: str, value: str):
    try:
        memory.add(documents=[value], ids=[key])
    except:
        memory.update(documents=[value], ids=[key])

def get_memory(key: str) -> str:
    try:
        result = memory.get(ids=[key])
        return result["documents"][0] if result["documents"] else ""
    except:
        return ""

print("✅ All Tools Ready!")


# In[7]:


# CELL 5 — State Schema

from typing import TypedDict,List
from langgraph.graph import StateGraph, END

class ResearchState(TypedDict):
    query: str  # User ka original question
    sub_queries: List[str]   
    web_results: str     # Tavily search results
    arxiv_results: str   # arXiv papers
    analysis: str        # Extracted insights
    draft: str           # Written report
    review: str          # Reviewer feedback
    review_score: int    # Quality score 1-10
    loop_count: int      # Kitni baar loop hua
    final_report: str    # Final polished report
    pdf_path: str        # PDF file path

print("✅ State Schema Ready!")


# In[8]:


# NEW CELL --- Query Planner Agent
#
# KAAM KYA KARTA HAI:
#   User ka ek broad topic leta hai
#   LLaMA se 5 focused sub-questions banata hai
#   Yeh sub-questions Researcher ko deta hai
#
# EXAMPLE:
#   Input:  'Impact of LLMs on AI Agents'
#   Output: [
#     'How do LLMs improve decision making in AI agents?',
#     'What are memory limitations of LLM-based agents?',
#     'LLM agents vs traditional rule-based agents comparison',
#     'Real world applications of LLM powered autonomous agents',
#     'Future challenges of LLM agents in production systems'
#   ]
#
# KYUN FAIDA:
#   Pehle: 1 query → 5 results = shallow report
#   Now:   5 queries → 25 results = deep, multi-angle report

import json as json_lib

def query_planner_node(state: ResearchState) -> dict:
    query = state["query"]
    print(f"\nQuery Planner: Breaking down topic...")
    print(f"   Original Query: {query}")

    # LLaMA se 5 sub-questions banana
    prompt = f"""You are a research strategist.

The user wants to research: "{query}"

Break this into exactly 5 specific, focused sub-questions that together cover the topic completely.
These sub-questions will each be searched separately to build a comprehensive research report.

IMPORTANT: Return ONLY a valid JSON array of 5 strings. No explanation, no markdown, no extra text.
Example format:
["sub-question 1", "sub-question 2", "sub-question 3", "sub-question 4", "sub-question 5"]
"""

    response = llm(prompt)

    # JSON parse karo --- agar fail ho toh fallback use karo
    try:
        response_clean = response.strip()
        start = response_clean.find("[")
        end = response_clean.rfind("]") + 1
        json_str = response_clean[start:end]
        sub_queries = json_lib.loads(json_str)
        sub_queries = sub_queries[:5]  # sirf 5 lo
    except Exception as e:
        print(f"   Warning: JSON parse failed ({e}), using fallback sub-queries")
        # Fallback: original query se 5 simple variations
        sub_queries = [
            f"{query} overview and introduction",
            f"{query} recent developments 2024",
            f"{query} challenges and limitations",
            f"{query} real world applications",
            f"{query} future research directions",
        ]

    print(f"\n   Generated {len(sub_queries)} Sub-Questions:")
    for i, sq in enumerate(sub_queries, 1):
        print(f"   {i}. {sq}")

    return {"sub_queries": sub_queries}

print("Query Planner Agent Ready!")


# In[9]:


# CELL 6 — Agent 1: Researcher Node
def researcher_node(state: ResearchState) -> dict:
    query = state["query"]
    print(f"\n🔍 Researching: {query}")

    web = web_search(query)
    papers = arxiv_search(query)

    save_memory("web_results", web)
    save_memory("arxiv_results", papers)

    print("✅ Research Done!")
    return {
        "web_results": web,
        "arxiv_results": papers
    }

print("✅ Researcher Agent Ready!")


# In[10]:


# ============================================================
# CELL 7 — Agent 2: Analyzer Node
# ============================================================
def analyzer_node(state: ResearchState) -> dict:
    print("\n🧠 Analyzing research...")

    prompt = f"""You are an expert research analyst.

Analyze the following research data and extract:
1. Key findings
2. Important trends
3. Paper comparisons
4. Research gaps
5. Important citations

Web Results:
{state['web_results']}

arXiv Papers:
{state['arxiv_results']}

Return a detailed structured analysis."""

    analysis = llm(prompt)
    save_memory("analysis", analysis)

    print("✅ Analysis Done!")
    return {"analysis": analysis}

print("✅ Analyzer Agent Ready!")


# In[11]:


# CELL 8 — Agent 3: Writer Node
def writer_node(state: ResearchState) -> dict:
    loop = state.get("loop_count", 0)
    review = state.get("review", "")

    print(f"\n✍️ Writing report (Attempt {loop + 1})...")

    improvement_note = ""
    if review:
        improvement_note = f"""
Previous Reviewer Feedback — MUST incorporate:
{review}
"""

    prompt = f"""You are an expert research writer.

Write a complete research report on: "{state['query']}"

Based on this analysis:
{state['analysis']}

{improvement_note}

Structure the report with these exact sections:
# Abstract
# Introduction
# Literature Review
# Key Findings
# Methodology Overview
# Results & Comparison
# Research Gaps
# Conclusion
# References

Make it detailed, academic, and well-cited."""

    draft = llm(prompt)
    save_memory("draft", draft)

    print("✅ Draft Written!")
    return {
        "draft": draft,
        "loop_count": loop + 1
    }

print("✅ Writer Agent Ready!")


# In[12]:


# ============================================================
# CELL 9 — Agent 4: Reviewer Node
# ============================================================
def reviewer_node(state: ResearchState) -> dict:
    print("\n🔎 Reviewing report...")

    prompt = f"""You are a strict academic reviewer.

Review this research report:
{state['draft']}

Evaluate on:
1. Accuracy & depth
2. Structure & flow
3. Citation quality
4. Clarity & grammar
5. Coverage of topic

Respond in this EXACT format:
SCORE: [number 1-10]
FEEDBACK: [detailed feedback]

Be strict. Only give 7+ if truly publication-ready."""

    review_response = llm(prompt)

    # Score extract karo
    try:
        score_match = re.search(r"SCORE:\s*(\d+)", review_response)
        score = int(score_match.group(1)) if score_match else 5
    except:
        score = 5

    feedback_match = re.search(r"FEEDBACK:(.*)", review_response, re.DOTALL)
    feedback = feedback_match.group(1).strip() if feedback_match else review_response

    save_memory("review", feedback)

    print(f"📊 Review Score: {score}/10")
    return {
        "review": feedback,
        "review_score": score
    }

print("✅ Reviewer Agent Ready!")


# In[13]:


# ============================================================
# CELL 10 — Agent 5: Refiner Node
# ============================================================
def refiner_node(state: ResearchState) -> dict:
    print("\n✨ Refining final report...")

    prompt = f"""You are a professional research editor.

Polish this research report to make it publication-ready:
{state['draft']}

Make it:
- Perfectly structured
- Professional tone
- Clean citations
- Concise but comprehensive

Return the complete final report only."""

    final = llm(prompt)
    save_memory("final_report", final)

    print("✅ Report Refined!")
    return {"final_report": final}

print("✅ Refiner Agent Ready!")


# In[25]:


# pip install fpdf


# In[43]:


get_ipython().system('pip uninstall --yes fpdf fpdf2 fpdf-py && pip install reportlab')


# In[14]:


# ============================================================
# CELL 11 — Agent 6: PDF Generator Node (ReportLab - Final Fix)
# ============================================================
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.platypus import HRFlowable
import datetime
import re as _re

def _safe_text(text: str) -> str:
    """Clean text for ReportLab — escapes HTML special chars."""
    # Remove or replace characters that break XML/HTML parsing in ReportLab
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')
    # Common unicode → ASCII
    replacements = {
        '\u2013': '-', '\u2014': '--',
        '\u2018': "'", '\u2019': "'",
        '\u201c': '"', '\u201d': '"',
        '\u2022': '*', '\u2026': '...',
        '\u2192': '-&gt;', '\u2190': '&lt;-',
        '\u2713': 'OK', '\u2717': 'X',
        '\u00b0': 'deg', '\u00b1': '+/-',
    }
    for uni, asc in replacements.items():
        text = text.replace(uni, asc)
    return text.strip()


def pdf_generator_node(state: ResearchState) -> dict:
    print("\n📄 Generating PDF...")

    filename = f"research_report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

    doc = SimpleDocTemplate(
        filename,
        pagesize=A4,
        rightMargin=20*mm,
        leftMargin=20*mm,
        topMargin=20*mm,
        bottomMargin=20*mm
    )

    # ── Styles ───────────────────────────────────────────────
    styles = getSampleStyleSheet()

    style_title = ParagraphStyle(
        'CustomTitle',
        parent=styles['Title'],
        fontSize=20,
        spaceAfter=6,
        textColor=colors.HexColor('#1a1a2e'),
        alignment=1  # center
    )
    style_subtitle = ParagraphStyle(
        'CustomSubtitle',
        parent=styles['Normal'],
        fontSize=11,
        spaceAfter=4,
        textColor=colors.HexColor('#444444'),
        alignment=1
    )
    style_meta = ParagraphStyle(
        'Meta',
        parent=styles['Normal'],
        fontSize=9,
        spaceAfter=2,
        textColor=colors.grey,
        alignment=1
    )
    style_h1 = ParagraphStyle(
        'H1',
        parent=styles['Heading1'],
        fontSize=14,
        spaceBefore=12,
        spaceAfter=4,
        textColor=colors.HexColor('#1a1a2e'),
        borderPad=4,
    )
    style_h2 = ParagraphStyle(
        'H2',
        parent=styles['Heading2'],
        fontSize=12,
        spaceBefore=8,
        spaceAfter=3,
        textColor=colors.HexColor('#16213e'),
    )
    style_h3 = ParagraphStyle(
        'H3',
        parent=styles['Heading3'],
        fontSize=11,
        spaceBefore=6,
        spaceAfter=2,
        textColor=colors.HexColor('#0f3460'),
    )
    style_body = ParagraphStyle(
        'Body',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=4,
        leading=14,
        textColor=colors.HexColor('#222222'),
    )
    style_bullet = ParagraphStyle(
        'Bullet',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=3,
        leading=13,
        leftIndent=15,
        textColor=colors.HexColor('#333333'),
    )

    # ── Build content ─────────────────────────────────────────
    story = []

    # Title block
    story.append(Paragraph("Autonomous Research Report", style_title))
    story.append(Paragraph(f"Topic: {_safe_text(state['query'])}", style_subtitle))
    story.append(Paragraph(
        f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}",
        style_meta
    ))
    story.append(Paragraph(
        f"Review Score: {state['review_score']}/10  |  Iterations: {state['loop_count']}",
        style_meta
    ))
    story.append(HRFlowable(width="100%", thickness=1,
                            color=colors.HexColor('#cccccc'), spaceAfter=12))

    # Report body
    report_text = state["final_report"]

    for raw_line in report_text.split("\n"):
        line = raw_line.strip()

        if not line:
            story.append(Spacer(1, 4))
            continue

        # Skip markdown horizontal rules
        if _re.match(r'^[-=\*_]{3,}$', line):
            story.append(HRFlowable(width="100%", thickness=0.5,
                                    color=colors.lightgrey, spaceAfter=4))
            continue

        # Skip markdown table separator rows |---|---|
        if _re.match(r'^[\|\s\-:]+$', line):
            continue

        safe = _safe_text(line)
        if not safe:
            continue

        # H1
        if line.startswith("# "):
            story.append(Paragraph(_safe_text(line[2:]), style_h1))

        # H2
        elif line.startswith("## "):
            story.append(Paragraph(_safe_text(line[3:]), style_h2))

        # H3
        elif line.startswith("### "):
            story.append(Paragraph(_safe_text(line[4:]), style_h3))

        # Bullet points
        elif line.startswith("- ") or line.startswith("* "):
            story.append(Paragraph(f"• {_safe_text(line[2:])}", style_bullet))

        # Numbered list
        elif _re.match(r'^\d+\.\s', line):
            story.append(Paragraph(_safe_text(line), style_bullet))

        # Body text
        else:
            story.append(Paragraph(safe, style_body))

    # ── Generate PDF ──────────────────────────────────────────
    doc.build(story)

    print(f"✅ PDF Saved: {filename}")
    return {"pdf_path": filename}

print("✅ PDF Generator Ready!")


# In[15]:


# ============================================================
# CELL 12 — Loop Logic (Conditional Edge)
# ============================================================
def should_rewrite(state: ResearchState) -> str:
    score = state.get("review_score", 0)
    loop = state.get("loop_count", 0)

    if score >= 7:
        print(f"✅ Quality OK (Score: {score}/10) → Going to Refiner")
        return "refine"
    elif loop >= 3:
        print(f"⚠️ Max loops reached → Going to Refiner anyway")
        return "refine"
    else:
        print(f"🔁 Score {score}/10 → Rewriting (Loop {loop})")
        return "rewrite"

print("✅ Loop Logic Ready!")


# In[ ]:





# In[16]:


# ============================================================
# CELL 13 — LangGraph Build
# ============================================================
graph = StateGraph(ResearchState)

# Nodes
graph.add_node("query planner",query_planner_node)
graph.add_node("researcher", researcher_node)
graph.add_node("analyzer", analyzer_node)
graph.add_node("writer", writer_node)
graph.add_node("reviewer", reviewer_node)
graph.add_node("refiner", refiner_node)
graph.add_node("pdf_generator", pdf_generator_node)

# Edges
graph.set_entry_point("query planner")
graph.add_edge("query planner", "researcher")
graph.add_edge("researcher", "analyzer")
graph.add_edge("analyzer", "writer")
graph.add_edge("writer", "reviewer")

# Conditional loop — score < 7 → rewrite, score >= 7 → refine
graph.add_conditional_edges(
    "reviewer",
    should_rewrite,
    {
        "rewrite": "writer",
        "refine": "refiner"
    }
)

graph.add_edge("refiner", "pdf_generator")
graph.add_edge("pdf_generator", END)

app = graph.compile()
print("✅ Graph Compiled Successfully!")


# In[17]:


# ============================================================
# CELL 14 — Visualize Graph
# ============================================================
from IPython.display import Image, display

try:
    display(Image(app.get_graph().draw_mermaid_png()))
except Exception:
    print(app.get_graph().draw_mermaid())


# In[18]:


# ============================================================
# CELL 15 — 🚀 RUN THE SYSTEM!
# ============================================================
user_query = "Impact of Large Language Models on Autonomous AI Agents"

print("🔬 Autonomous Multi-Agent Research System")
print(f"📌 Topic: {user_query}")
print("=" * 60)

initial_state = {
    "query": user_query,
    "sub_queries": [],
    "web_results": "",
    "arxiv_results": "",
    "analysis": "",
    "draft": "",
    "review": "",
    "review_score": 0,
    "loop_count": 0,
    "final_report": "",
    "pdf_path": ""
}

result = app.invoke(initial_state)

print("\n" + "=" * 60)
print("🎉 RESEARCH COMPLETE!")
print(f"📊 Final Score: {result['review_score']}/10")
print(f"🔁 Total Iterations: {result['loop_count']}")
print(f"📄 PDF Saved: {result['pdf_path']}")
print("=" * 60)
print("\n📋 FINAL REPORT PREVIEW (first 1000 chars):")
print(result["final_report"][:1000])