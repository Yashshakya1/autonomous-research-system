from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import backend
import os

app = FastAPI()

# Make sure Reports dir exists to serve PDF files
os.makedirs("reports", exist_ok=True)

# Mount the static directory to route "/" to the index.html and its assets
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/reports", StaticFiles(directory="reports"), name="reports")

@app.get("/")
def index():
    return FileResponse("static/index.html")

class QueryRequest(BaseModel):
    query: str

@app.post("/api/research")
def do_research(req: QueryRequest):
    print(f"Starting research on: {req.query}")
    try:
        result = backend.run_agent_workflow(req.query)
        # Ensure pdf_path is accessible from the frontend
        if result["pdf_path"]:
            result["pdf_url"] = "/" + result["pdf_path"]
        else:
            result["pdf_url"] = None
        return {"status": "success", "data": result}
    except Exception as e:
        print(f"Error during research: {str(e)}")
        return {"status": "error", "message": str(e)}

