import sys
import io

# Ensure UTF-8 output encoding for terminals that default to CP1252 (e.g. Windows)
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

from playwright.sync_api import sync_playwright
import ddddocr

ocr = ddddocr.DdddOcr()

def get_captcha_text(page):
    captcha_elem = page.locator("img[src*='captcha'], img[src*='Captcha'], #ContentPlaceHolder1_imgCaptcha").first
    captcha_elem.screenshot(path="captcha.png")
    with open("captcha.png", "rb") as f:
        result = ocr.classification(f.read())
    # Explicitly cast to string to satisfy the type checker
    text = str(result).strip().upper()
    print(f"🔍 CAPTCHA detected: {text}")
    return text

def verify_details(body_text, company_name, email):
    results = {}

    # Check company name
    if company_name and company_name.strip():
        if company_name.strip().lower() in body_text.lower():
            results["company"] = f"✅ Company Verified: '{company_name}' found"
        else:
            results["company"] = f"❌ Company NOT matched: '{company_name}' not found"
    else:
        results["company"] = "ℹ️ Company match: Not checked (no name provided)"

    # Check email
    if email and email.strip():
        if email.strip().lower() in body_text.lower():
            results["email"] = f"✅ Email Verified: '{email}' found"
        else:
            results["email"] = f"❌ Email NOT matched: '{email}' not found"
    else:
        results["email"] = "ℹ️ Email match: Not checked (no email provided)"

    # Overall verdict
    if "❌" in results["company"] or "❌" in results["email"]:
        results["verdict"] = "❌ NOT VERIFIED"
    elif "✅" in results["company"] and "✅" in results["email"]:
        results["verdict"] = "🎉 FULLY VERIFIED"
    elif "✅" in results["company"] or "✅" in results["email"]:
        results["verdict"] = "⚠️ PARTIALLY VERIFIED"
    else:
        results["verdict"] = "✅ VERIFIED (Udyam ID valid)"

    return results

def navigate_to_verify(page):
    for nav_attempt in range(3):
        try:
            print(f"🔄 Navigation attempt {nav_attempt+1}...")
            page.locator("text=Print/Verify").hover(timeout=8000)
            page.wait_for_timeout(200)
            page.locator("text=Verify Udyam Registration").click(force=True, timeout=8000)
            page.wait_for_load_state("domcontentloaded", timeout=30000)
            page.wait_for_timeout(800)
            print("✅ Verify page opened")
            return True
        except Exception as e:
            print(f"⚠️ Navigation failed: {e}, retrying...")
            page.wait_for_timeout(1000)
    return False

def verify_company(udyam_no: str, company_name: str = "", email: str = "", headless: bool = False) -> dict:
    results = {
        "success": False,
        "udyam_no": udyam_no,
        "company_name": company_name,
        "email": email,
        "company_status": "Not Checked",
        "email_status": "Not Checked",
        "verdict": "Not Verified",
        "error": None,
        "raw_text": ""
    }

    try:
        with sync_playwright() as p:
            # Launch chromium at full speed (no slow_mo)
            browser = p.chromium.launch(headless=headless)
            page = browser.new_page()
            page.set_default_timeout(60000)

            print("🌐 Opening Udyam Registration homepage...")
            page.goto(
                "https://www.udyamregistration.gov.in/Default.aspx",
                wait_until="domcontentloaded",
                timeout=45000
            )
            page.wait_for_timeout(300)
            print("✅ Homepage opened")

            success = navigate_to_verify(page)
            if not success:
                print("⚠️ Navigation failed, trying direct URL fallback...")
                page.goto(
                    "https://udyamregistration.gov.in/Udyam_Verify.aspx",
                    wait_until="domcontentloaded",
                    timeout=45000
                )
                page.wait_for_timeout(1000)
                print("✅ Verify page opened via direct URL fallback")

            # Fill Udyam number
            page.locator('input[type="text"]').first.fill(udyam_no)
            print(f"✅ Udyam number entered: {udyam_no}")

            # CAPTCHA retry loop
            passed = False
            for attempt in range(5):
                print(f"\n--- CAPTCHA Attempt {attempt+1} ---")
                captcha_text = get_captcha_text(page)

                captcha_input = page.locator(
                    "#ContentPlaceHolder1_txtCaptcha, input[name*='Captcha'], input[name*='captcha'], input[placeholder*='erification']"
                ).first
                captcha_input.fill(captcha_text)
                print(f"✅ Typed: {captcha_text}")

                page.wait_for_timeout(200)
                page.locator("#ctl00_ContentPlaceHolder1_btnVerify").click()
                
                # Wait for postback and rendering (2.5 seconds is safe and prevents race conditions)
                page.wait_for_timeout(2500)

                body_text = page.locator("body").inner_text()
                body_text_lower = body_text.lower()
                if "invalid" in body_text_lower or "wrong" in body_text_lower or "incorrect" in body_text_lower:
                    print("❌ Wrong CAPTCHA, retrying...")
                    continue
                else:
                    print("✅ CAPTCHA passed! Company details loaded.")
                    passed = True
                    results["success"] = True
                    results["raw_text"] = body_text
                    
                    # Verify details
                    details = verify_details(body_text, company_name, email)
                    results["company_status"] = details["company"]
                    results["email_status"] = details["email"]
                    results["verdict"] = details["verdict"]

                    # Let user inspect in headful mode
                    if not headless:
                        input("\n👀 Check the browser. Press ENTER when done...")
                    break
            
            if not passed:
                results["error"] = "Failed to solve CAPTCHA after 5 attempts."
                results["verdict"] = "❌ CAPTCHA FAILED"

            browser.close()
    except Exception as e:
        results["error"] = str(e)
        results["verdict"] = "❌ ERROR OCCURRED"
        print(f"❌ Error during verification: {e}")

    return results

if __name__ == "__main__":
    # Test values
    test_udyam = "UDYAM-TN-24-0172309"
    test_company = "ECHO DIGITAL WORKS"
    test_email = "echodigitlaworks@gmail.com"
    
    print("🚀 Starting Standalone Udyam Verification...")
    res = verify_company(test_udyam, test_company, test_email, headless=False)
    
    print("\n========== VERIFICATION RESULT ==========")
    print(f"Udyam No: {res['udyam_no']}")
    print(res["company_status"])
    print(res["email_status"])
    print(f"Verdict: {res['verdict']}")
    if res["error"]:
        print(f"Error: {res['error']}")
    print("=========================================")