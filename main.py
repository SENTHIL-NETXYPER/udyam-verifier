import sys
import io
import os
import uvicorn
# Ensure UTF-8 output encoding for terminals that default to CP1252 (e.g. Windows)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import argparse
import asyncio
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from verifier import verify_company

# FastAPI Configuration
BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

app = FastAPI(title="Udyam Verifier API")
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")

@app.get("/health")
def health():
    return {
        "status": "ok",
        "message": "API is working"
    }
@app.get("/playwright-test")
def playwright_test():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        browser.close()

    return {"status": "playwright working"}
            
@app.post("/verify", response_class=HTMLResponse)
async def verify(
    request: Request,
    udyam_no: str = Form(...),
    company_name: str = Form(""),
    email: str = Form("")
):
    # Run the playwright automation inside a worker thread to keep the server responsive
    res = await asyncio.to_thread(
        verify_company, 
        udyam_no=udyam_no.strip(), 
        company_name=company_name.strip(), 
        email=email.strip(), 
        headless=True
    )
    
    return templates.TemplateResponse(
        request=request,
        name="result.html",
        context={
            "udyam_no": udyam_no.strip(),
            "company_name": company_name.strip(),
            "email": email.strip(),
            "company_status": res["company_status"],
            "email_status": res["email_status"],
            "verdict": res["verdict"],
            "error": res["error"],
            "raw_text": res["raw_text"]
        }
    )

def run_cli():
    parser = argparse.ArgumentParser(description="Udyam Registration Verifier CLI / Server")
    parser.add_argument("-u", "--udyam", type=str, help="Udyam Registration Number (e.g., UDYAM-TN-24-0172309)")
    parser.add_argument("-c", "--company", type=str, default="", help="Company Name to verify (optional)")
    parser.add_argument("-e", "--email", type=str, default="", help="Email to verify (optional)")
    parser.add_argument("--headless", action="store_true", help="Run browser in headless mode (default: False)")

    args = parser.parse_args()

    # If CLI arguments are provided, execute in CLI mode
    if args.udyam:
        print("\n🔍 Initiating verification with the following details:")
        print(f"   • Udyam Number:  {args.udyam}")
        if args.company:
            print(f"   • Company Name:  {args.company}")
        if args.email:
            print(f"   • Email Address: {args.email}")
        print(f"   • Headless Mode: {args.headless}")
        print("-" * 50)

        # Call the verification function
        res = verify_company(args.udyam, args.company, args.email, headless=args.headless)

        print("\n" + "=" * 50)
        print("                VERIFICATION REPORT                ")
        print("=" * 50)
        print(f"Udyam Number  : {res['udyam_no']}")
        print(f"Company Match : {res['company_status']}")
        print(f"Email Match   : {res['email_status']}")
        print(f"Verdict       : {res['verdict']}")
        if res["error"]:
            print(f"Error Details : {res['error']}")
        print("=" * 50 + "\n")

        if not res["success"]:
            sys.exit(1)
    else:
        port = int(os.environ.get("PORT", 8000))
        print(f"🚀 Starting Udyam Verifier web interface on port {port}")

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=port
    )

if __name__ == "__main__":
    run_cli()
