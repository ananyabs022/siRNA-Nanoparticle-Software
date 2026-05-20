from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from threading import Thread
import io

from siUltimate import Pipeline
from jobs import Job, JobStatus

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# In-memory job storage
jobs = {}

# Home route serving form.html
@app.get("/", response_class=HTMLResponse)
async def get_form(request: Request):
    return templates.TemplateResponse("form.html", {"request": request})

# Handle form submission, create job and run Pipeline
@app.post("/submit")
async def submit_job(request: Request):
    data = await request.json()
    input_sequence = data.get("sequence", "")
    nanoparticle = data.get("nanoparticle", "None")
    job = Job(input_sequence, nanoparticle)
    jobs[job.id] = job

    # Run pipeline in background thread
    def run_pipeline():
        pipeline = Pipeline(job, input_sequence, nanoparticle)
        pipeline.job.status = JobStatus.RUNNING
        pipeline.run()

    Thread(target=run_pipeline).start()

    return JSONResponse({"job_id": job.id})

# Status page and job status endpoint
@app.get("/status", response_class=HTMLResponse)
async def status_page(request: Request, job_id: str):
    job = jobs.get(job_id)
    if not job:
        return JSONResponse({"error": "Job not found"}, status_code=404)
    return templates.TemplateResponse("status.html", {"request": request, "job": job.to_dict()})

# Output page
@app.get("/output", response_class=HTMLResponse)
async def output_page(request: Request, job_id: str):
    job = jobs.get(job_id)
    if not job:
        return JSONResponse({"error": "Job not found"}, status_code=404)
    return templates.TemplateResponse("output.html", {"request": request, "job": job.to_dict()})

# Raw output JSON endpoint
@app.get("/output/json/{job_id}")
async def output_json(job_id: str):
    job = jobs.get(job_id)
    if not job:
        return JSONResponse({"error": "Job not found"}, status_code=404)
    if job.status != "complete":
        return JSONResponse({"error": "Job not complete yet"}, status_code=400)
    return JSONResponse({"id": job.id, "output": job.output.to_dict(orient='records')})

def dataframe_to_csv_response(df, job_id: str):
    buffer = io.StringIO()
    df.to_csv(buffer, index=False)
    buffer.seek(0)

    return StreamingResponse(
        buffer,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=job_{job_id}_output.csv"}
    )

# CSV data output endpoint
@app.get("/output/csv/{job_id}")
async def output_csv(job_id: str):
    job = jobs.get(job_id)
    if not job:
        return JSONResponse({"error": "Job not found"}, status_code=404)
    if job.status != "complete":
        return JSONResponse({"error": "Job not complete yet"}, status_code=400)
    return dataframe_to_csv_response(job.output, job_id)