import asyncio
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Query
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from security_engine import security_engine


@asynccontextmanager
async def lifespan(app):
    print("================================")
    print("       HACKPREV SECURITY")
    print(" Prevention-First API Protection")
    print("================================")
    print("Dashboard: http://127.0.0.1:8000/")
    print("Sample:    http://127.0.0.1:8000/sample")
    print("API Docs:  http://127.0.0.1:8000/docs")
    yield
    print("HACKPREV server stopped.")


app = FastAPI(title="HACKPREV Security", lifespan=lifespan)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATE_DIR = BASE_DIR / "templates"

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def load_dashboard():
    file_path = TEMPLATE_DIR / "dashboard.html"
    if not file_path.exists():
        return "<h1>HACKPREV Dashboard file not found</h1>"

    html = file_path.read_text(encoding="utf-8")

    if 'id="hackprev-live-queue"' not in html:
        panel = """
<section id="hackprev-live-queue" style="margin:25px 0;padding:22px;background:#101c2d;color:#e5edf7;border:1px solid #263b55;border-radius:16px;font-family:Arial,sans-serif;">
<style>
#hackprev-live-queue .hq-grid{display:grid;grid-template-columns:1fr 1fr;gap:18px}
#hackprev-live-queue .hq-card{background:#17263b;padding:16px;border-radius:12px;min-width:0}
#hackprev-live-queue .hq-row{display:flex;justify-content:space-between;gap:10px;padding:10px;margin:7px 0;background:#203149;border-radius:8px;font-size:13px}
#hackprev-live-queue .hq-green{color:#42e6a4}
#hackprev-live-queue .hq-yellow{color:#ffd166}
#hackprev-live-queue .hq-table{max-height:260px;overflow:auto}
@media(max-width:650px){#hackprev-live-queue .hq-grid{grid-template-columns:1fr}}
</style>
<h2 style="margin:0 0 8px;color:#42e6a4">LIVE QUEUE MONITOR</h2>
<p style="color:#9fb2ca">Real-time request execution and waiting status</p>
<div class="hq-grid">
<div class="hq-card">
<h3 class="hq-green">ACTIVE REQUESTS <span id="hq-active-count">0</span></h3>
<div id="hq-active-list" class="hq-table">Waiting for live requests...</div>
</div>
<div class="hq-card">
<h3 class="hq-yellow">WAITING QUEUE <span id="hq-wait-count">0</span></h3>
<div id="hq-wait-list" class="hq-table">No requests waiting</div>
</div>
</div>
<p id="hq-updated" style="color:#9fb2ca;font-size:12px;margin-top:14px">Connecting to security engine...</p>
</section>
<script>
(function(){
 const root=document.getElementById('hackprev-live-queue');
 if(!root)return;
 function safe(value){const d=document.createElement('div');d.textContent=value;return d.innerHTML;}
 async function refreshQueue(){
  try{
   const response=await fetch('/api/security/queue',{cache:'no-store'});
   if(!response.ok)throw new Error('Queue API unavailable');
   const data=await response.json();
   document.getElementById('hq-active-count').textContent=data.active_count;
   document.getElementById('hq-wait-count').textContent=data.waiting_count;
   const active=document.getElementById('hq-active-list');
   const waiting=document.getElementById('hq-wait-list');
<<<<<<< HEAD
   active.innerHTML=data.active_requests.length?data.active_requests.map(x=>'<div class="hq-row"><b>'+safe(x.request_id)+'</b><span class="hq-green">PROCESSING · '+safe(x.priority)+'</span></div>').join(''):'No active requests';
   waiting.innerHTML=data.waiting_requests.length?data.waiting_requests.map(x=>'<div class="hq-row"><b>'+safe(x.request_id)+'</b><span class="hq-yellow">WAITING · #'+safe(x.position)+'</span></div>').join(''):'No requests waiting';
=======
   active.innerHTML=data.active_requests.length?data.active_requests.map(x=>'<div class=\"hq-row\"><b>'+safe(x.request_id)+'</b><span class=\"hq-green\">PROCESSING · '+safe(x.priority)+'</span></div>').join(''):'No active requests';
   waiting.innerHTML=data.waiting_requests.length?data.waiting_requests.map(x=>'<div class=\"hq-row\"><b>'+safe(x.request_id)+'</b><span class=\"hq-yellow\">WAITING · #'+safe(x.position)+'</span></div>').join(''):'No requests waiting';
>>>>>>> 30eca15ab4de9538843ec3a6a46cfe32af9497b0
   document.getElementById('hq-updated').textContent='Live update: '+new Date().toLocaleTimeString();
  }catch(error){
   document.getElementById('hq-updated').textContent='Queue monitor reconnecting...';
  }
 }
 refreshQueue();
 setInterval(refreshQueue,1000);
})();
</script>
"""
        if "</main>" in html:
            html = html.replace("</main>", panel + "</main>", 1)
        elif "</body>" in html:
            html = html.replace("</body>", panel + "</body>", 1)
        else:
            html += panel

    return html


@app.get("/", response_class=HTMLResponse)
@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard():
    return HTMLResponse(load_dashboard())


@app.get("/sample")
async def sample():
    sample_file = BASE_DIR / "sample_app" / "index.html"
    if sample_file.exists():
        return FileResponse(str(sample_file))
    return HTMLResponse("<h1>Sample Store not found</h1>")


@app.get("/api/demo")
async def demo(request: Request,
               cost: int = Query(5),
               priority: str = Query("normal"),
               email: str = Query(None)):
    source_ip = request.client.host if request.client else "unknown"

    acquired = await security_engine.check_and_acquire(
        cost, priority, email, source_ip
    )

    if not acquired:
        return JSONResponse({
            "status": "REJECTED",
            "reasoning": security_engine.get_reasoning(),
            "stats": security_engine.get_stats()
        }, status_code=429)

    request_id = next(
        (key for key in security_engine.active_requests
         if key.startswith("REQ-")), None
    )
    await asyncio.sleep(3)
    await security_engine.release(request_id)

    return {
        "status": "ACCEPTED",
        "message": "Request processed by HACKPREV.",
        "stats": security_engine.get_stats()
    }


@app.get("/api/security/stats")
async def stats():
    return security_engine.get_stats()


@app.get("/api/security/queue")
async def queue_status():
    return security_engine.get_queue_status()


@app.get("/api/security/events")
async def events():
    return security_engine.get_events()


@app.get("/api/security/reasoning")
async def reasoning():
    return security_engine.get_reasoning()


@app.post("/api/security/reset")
async def reset():
    result = security_engine.reset_stats()
    if not result:
        return JSONResponse({
            "status": "BUSY",
            "message": "Finish active and waiting requests before reset."
        }, status_code=409)
    return {"status": "SUCCESS", "message": "Security statistics reset."}


@app.post("/api/security/simulate-identity-rotation")
async def simulate_identity_rotation(count: int = 12):
    results = []
    for i in range(min(max(count, 1), 30)):
        accepted = await security_engine.check_and_acquire(
            1, "normal",
            "attacker{}@example.test".format(i),
            "192.0.2.{}".format(i + 1)
        )
        results.append({
            "request": i + 1,
            "decision": "ACCEPTED" if accepted else "REJECTED"
        })
        if accepted:
            await security_engine.release()
    return {
        "results": results,
        "reasoning": security_engine.get_reasoning(),
        "queue": security_engine.get_queue_status()
    }


@app.get("/api/health")
async def health():
    return {
        "status": "OK",
        "service": "HACKPREV",
        "queue": security_engine.get_queue_status()
    }
<<<<<<< HEAD
=======
}
>>>>>>> 30eca15ab4de9538843ec3a6a46cfe32af9497b0
