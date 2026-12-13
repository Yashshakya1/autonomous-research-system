import os
import json as json_lib
import re
import time
import datetime
from typing import TypedDict, List
from dotenv import load_dotenv

from langchain_groq import ChatGroq
from tavily import TavilyClient
import arxiv
import chromadb
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from langgraph.graph import StateGraph, END
from gtts import gTTS

load_dotenv(override=True)
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
_fallback_env = os.getenv("GROQ_FALLBACK_MODELS", "openai/gpt-oss-120b")

MODEL_CANDIDATES = list(dict.fromkeys(
    m.strip() for m in [GROQ_MODEL, *_fallback_env.split(",")] if m.strip()
))

_clients = {
    model_name: ChatGroq(
        model_name=model_name,
        api_key=GROQ_API_KEY,
        temperature=0.7,
    )
    for model_name in MODEL_CANDIDATES
}
llama = _clients[MODEL_CANDIDATES[0]]


def llm(prompt: str) -> str:
    """Invoke the configured Groq model with rate-limit retries and fallback models."""
    last_error = None
    for model_name in MODEL_CANDIDATES:
        client = _clients[model_name]
        for attempt in range(3):
            try:
                return client.invoke(prompt).content
            except Exception as err:
                last_error = err
                err_str = str(err).lower()
                is_rate_limit = "429" in err_str or "rate_limit" in err_str or "rate limit" in err_str
                if is_rate_limit and attempt < 2:
                    time.sleep(2 * (attempt + 1))
                    continue
                # Move to the next fallback model on model_not_found or exhausted retries
                break
    raise last_error

tavily = TavilyClient(api_key=TAVILY_API_KEY)

def web_search(query: str) -> str:
    query = query[:400]
    try:
        results = tavily.search(query=query, max_results=5)
        output = ""
        for r in results.get("results", []):
            title = r.get("title", "Untitled")
            url = r.get("url", "")
            content = (r.get("content") or "")[:300]
            output += f"Title: {title}\nURL: {url}\nContent: {content}\n\n"
        return output or "No web search results found."
    except Exception as e:
        print("Web search failed:", e)
        return "Web search unavailable for this query."

arxiv_client = arxiv.Client()

def arxiv_search(query: str) -> str:
    query = query[:300]
    search = arxiv.Search(
        query=query,
        max_results=5,
        sort_by=arxiv.SortCriterion.Relevance
    )
    output = ""
    try:
        for paper in arxiv_client.results(search):
            output += f"Title: {paper.title}\nAuthors: {', '.join(str(a) for a in paper.authors[:3])}\nSummary: {paper.summary[:300]}\nURL: {paper.entry_id}\n\n"
    except Exception as e:
        print("arXiv search failed:", e)
    return output or "No arXiv papers retrieved."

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

class ResearchState(TypedDict):
    query: str
    sub_queries: List[str]   
    web_results: str     
    arxiv_results: str   
    analysis: str        
    draft: str           
    review: str          
    review_score: int    
    loop_count: int      
    final_report: str    
    pdf_path: str        
    audio_path: str        

def query_planner_node(state: ResearchState) -> dict:
    query = state["query"]
    prompt = f"""You are a research strategist.
The user wants to research: "{query}"

Break this into exactly 5 specific, focused sub-questions that together cover the topic completely.

IMPORTANT: Return ONLY a valid JSON array of 5 strings. No explanation, no markdown.
Example format:
["sub-question 1", "sub-question 2", "sub-question 3", "sub-question 4", "sub-question 5"]
"""
    response = llm(prompt)
    try:
        response_clean = response.strip()
        start = response_clean.find("[")
        end = response_clean.rfind("]") + 1
        sub_queries = json_lib.loads(response_clean[start:end])[:5]
    except Exception:
        sub_queries = [
            f"{query} overview and introduction",
            f"{query} recent developments 2024",
            f"{query} challenges and limitations",
            f"{query} real world applications",
            f"{query} future research directions",
        ]
    return {"sub_queries": sub_queries}

def researcher_node(state: ResearchState) -> dict:
    query = state["query"]
    web = web_search(query)
    papers = arxiv_search(query)
    save_memory("web_results", web)
    save_memory("arxiv_results", papers)
    return {"web_results": web, "arxiv_results": papers}

def analyzer_node(state: ResearchState) -> dict:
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
    return {"analysis": analysis}

def writer_node(state: ResearchState) -> dict:
    loop = state.get("loop_count", 0)
    review = state.get("review", "")
    improvement_note = f"\nPrevious Reviewer Feedback — MUST incorporate:\n{review}\n" if review else ""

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
    return {"draft": draft, "loop_count": loop + 1}

def reviewer_node(state: ResearchState) -> dict:
    prompt = f"""You are a strict academic reviewer.
Review this research report:
{state['draft']}
Evaluate on Analysis & Depth, Structure, Citations, Grammar.
Respond in this EXACT format:
SCORE: [number 1-10]
FEEDBACK: [detailed feedback]"""
    review_response = llm(prompt)
    try:
        score_match = re.search(r"SCORE:\s*(\d+)", review_response)
        score = int(score_match.group(1)) if score_match else 5
    except:
        score = 5

    feedback_match = re.search(r"FEEDBACK:(.*)", review_response, re.DOTALL)
    feedback = feedback_match.group(1).strip() if feedback_match else review_response
    save_memory("review", feedback)
    return {"review": feedback, "review_score": score}

def refiner_node(state: ResearchState) -> dict:
    prompt = f"""You are a professional research editor.
Polish this research report to make it publication-ready:
{state['draft']}
Make it: perfectly structured, professional tone, clean citations, comprehensive.
Return the complete final report only."""
    final = llm(prompt)
    save_memory("final_report", final)
    return {"final_report": final}

def _safe_text(text: str) -> str:
    """Clean text for ReportLab — escapes HTML special chars."""
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')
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
    if not os.path.exists('reports'):
        os.makedirs('reports')
    filename = f"reports/research_report_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

    doc = SimpleDocTemplate(
        filename,
        pagesize=A4,
        rightMargin=20*mm,
        leftMargin=20*mm,
        topMargin=20*mm,
        bottomMargin=20*mm
    )

    styles = getSampleStyleSheet()

    style_title = ParagraphStyle('CustomTitle', parent=styles['Title'], fontSize=20, spaceAfter=6, textColor=colors.HexColor('#1a1a2e'), alignment=1)
    style_subtitle = ParagraphStyle('CustomSubtitle', parent=styles['Normal'], fontSize=11, spaceAfter=4, textColor=colors.HexColor('#444444'), alignment=1)
    style_meta = ParagraphStyle('Meta', parent=styles['Normal'], fontSize=9, spaceAfter=2, textColor=colors.grey, alignment=1)
    style_h1 = ParagraphStyle('H1', parent=styles['Heading1'], fontSize=14, spaceBefore=12, spaceAfter=4, textColor=colors.HexColor('#1a1a2e'), borderPad=4)
    style_h2 = ParagraphStyle('H2', parent=styles['Heading2'], fontSize=12, spaceBefore=8, spaceAfter=3, textColor=colors.HexColor('#16213e'))
    style_h3 = ParagraphStyle('H3', parent=styles['Heading3'], fontSize=11, spaceBefore=6, spaceAfter=2, textColor=colors.HexColor('#0f3460'))
    style_body = ParagraphStyle('Body', parent=styles['Normal'], fontSize=10, spaceAfter=4, leading=14, textColor=colors.HexColor('#222222'))
    style_bullet = ParagraphStyle('Bullet', parent=styles['Normal'], fontSize=10, spaceAfter=3, leading=13, leftIndent=15, textColor=colors.HexColor('#333333'))

    story = []

    story.append(Paragraph("Autonomous Research Report", style_title))
    story.append(Paragraph(f"Topic: {_safe_text(state['query'])}", style_subtitle))
    story.append(Paragraph(f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}", style_meta))
    story.append(Paragraph(f"Review Score: {state['review_score']}/10  |  Iterations: {state['loop_count']}", style_meta))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#cccccc'), spaceAfter=12))

    report_text = state["final_report"]

    for raw_line in report_text.split("\n"):
        line = raw_line.strip()

        if not line:
            story.append(Spacer(1, 4))
            continue

        if re.match(r'^[-=\*_]{3,}$', line):
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey, spaceAfter=4))
            continue

        if re.match(r'^[\|\s\-:]+$', line):
            continue

        safe = _safe_text(line)
        if not safe:
            continue

        if line.startswith("# "):
            story.append(Paragraph(_safe_text(line[2:]), style_h1))
        elif line.startswith("## "):
            story.append(Paragraph(_safe_text(line[3:]), style_h2))
        elif line.startswith("### "):
            story.append(Paragraph(_safe_text(line[4:]), style_h3))
        elif line.startswith("- ") or line.startswith("* "):
            story.append(Paragraph(f"• {_safe_text(line[2:])}", style_bullet))
        elif re.match(r'^\d+\.\s', line):
            story.append(Paragraph(_safe_text(line), style_bullet))
        else:
            story.append(Paragraph(safe, style_body))

    doc.build(story)

    # --- Audio Generation (Podcast) ---
    audio_filename = f"reports/audio_summary_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.mp3"
    try:
        # Extract introductory podcast script
        intro_text = f"Welcome to your AI Research Summary on the topic: {state['query']}. " + state['final_report'][:1500]
        tts = gTTS(text=intro_text, lang='en', slow=False)
        tts.save(audio_filename)
    except Exception as e:
        print("Audio compilation failed:", e)
        audio_filename = ""

    return {"pdf_path": filename, "audio_path": audio_filename}

def should_rewrite(state: ResearchState) -> str:
    score = state.get("review_score", 0)
    loop = state.get("loop_count", 0)
    if score >= 7 or loop >= 3:
        return "refine"
    return "rewrite"

graph = StateGraph(ResearchState)
graph.add_node("query planner", query_planner_node)
graph.add_node("researcher", researcher_node)
graph.add_node("analyzer", analyzer_node)
graph.add_node("writer", writer_node)
graph.add_node("reviewer", reviewer_node)
graph.add_node("refiner", refiner_node)
graph.add_node("pdf_generator", pdf_generator_node)

graph.set_entry_point("query planner")
graph.add_edge("query planner", "researcher")
graph.add_edge("researcher", "analyzer")
graph.add_edge("analyzer", "writer")
graph.add_edge("writer", "reviewer")
graph.add_conditional_edges("reviewer", should_rewrite, {"rewrite": "writer", "refine": "refiner"})
graph.add_edge("refiner", "pdf_generator")
graph.add_edge("pdf_generator", END)

app = graph.compile()

def run_agent_workflow(user_query: str) -> dict:
    initial_state = {
        "query": user_query, "sub_queries": [], "web_results": "", "arxiv_results": "",
        "analysis": "", "draft": "", "review": "", "review_score": 0, "loop_count": 0,
        "final_report": "", "pdf_path": "", "audio_path": ""
    }
    result = app.invoke(initial_state)
    return {
        "score": result["review_score"],
        "iterations": result.get("loop_count", 0),
        "pdf_path": result.get("pdf_path", ""),
        "audio_path": result.get("audio_path", ""),
        "report": result.get("final_report", ""),
        "sub_queries": result.get("sub_queries", [])
    }
