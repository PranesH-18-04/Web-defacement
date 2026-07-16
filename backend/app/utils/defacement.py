import os
import hashlib
import re
from typing import Dict, Any, Tuple
from PIL import Image, ImageDraw, ImageFont

# Defacement keyword list
DEFACEMENT_KEYWORDS = [
    "hacked by", "defaced", "own3d", "pwned", "security breach",
    "allah", "anonymous", "cyber army", "indonesian hacker",
    "exploit", "rootkit", "system compromise", "hackers", "hacker"
]

def create_fallback_screenshot(output_path: str, url: str, status_msg: str = "Fallback Snapshot"):
    """Generates a fallback image if Playwright is not installed or crashes."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    img = Image.new("RGB", (1280, 800), color=(15, 23, 42))  # Slate dark mode
    draw = ImageDraw.Draw(img)
    
    # Draw simple visual mock representation
    draw.rectangle([50, 50, 1230, 750], outline=(51, 65, 85), width=2)
    draw.text((100, 100), "DEFACE GUARD - SECURE ACTIVE AGENT", fill=(99, 102, 241))
    draw.text((100, 150), f"Target URL: {url}", fill=(255, 255, 255))
    draw.text((100, 200), f"Status: {status_msg}", fill=(244, 63, 94) if "Error" in status_msg else (34, 197, 94))
    draw.text((100, 250), f"Timestamp: {datetime_for_fallback()}", fill=(148, 163, 184))
    
    img.save(output_path)

def datetime_for_fallback() -> str:
    import datetime
    return datetime.datetime.utcnow().isoformat()

def capture_screenshot_and_dom(url: str, output_path: str) -> Dict[str, Any]:
    """
    Uses Playwright to capture screenshot and DOM contents.
    Falls back to HTTP client and fallback image generator if Playwright fails.
    """
    # Create static directory
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        # Playwright not installed in environment, fallback to standard HTTP fetch + mock image
        return run_fallback_capture(url, output_path, "Playwright library not installed")

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                viewport={"width": 1280, "height": 800},
                ignore_https_errors=True,
                user_agent="DefaceGuard Security Scanner/1.0"
            )
            page = context.new_page()
            
            # Navigate with 15s timeout
            page.goto(url, timeout=15000, wait_until="networkidle")
            
            # Take screenshot
            page.screenshot(path=output_path)
            
            html = page.content()
            title = page.title()
            dom_hash = hashlib.sha256(html.encode("utf-8")).hexdigest()
            
            browser.close()
            
            return {
                "success": True,
                "dom_hash": dom_hash,
                "title": title,
                "html": html,
                "error": None
            }
    except Exception as e:
        return run_fallback_capture(url, output_path, f"Playwright capture error: {str(e)}")

def run_fallback_capture(url: str, output_path: str, reason: str) -> Dict[str, Any]:
    """Generates snapshot details using basic HTTP request and fallback image generator."""
    import httpx
    dom_hash = ""
    html = ""
    title = "Fallback Title"
    
    try:
        with httpx.Client(timeout=5.0, verify=False) as client:
            resp = client.get(url)
            html = resp.text
            dom_hash = hashlib.sha256(html.encode("utf-8")).hexdigest()
            # Extract title using regex
            match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE)
            if match:
                title = match.group(1).strip()
            create_fallback_screenshot(output_path, url, "Active Scan Successful (Mock Image)")
            success = True
            error_msg = None
    except Exception as e:
        create_fallback_screenshot(output_path, url, f"Error: {reason} | Connection: {str(e)}")
        success = False
        error_msg = f"{reason} | HTTP connection failed: {str(e)}"
        
    return {
        "success": success,
        "dom_hash": dom_hash,
        "title": title,
        "html": html,
        "error": error_msg
    }

def compare_screenshots(image1_path: str, image2_path: str) -> float:
    """
    Compares two screenshots. Returns a similarity percentage (0.0 to 100.0).
    Resizes both to 800x600, converts to grayscale, and computes Mean Squared Error.
    """
    if not os.path.exists(image1_path) or not os.path.exists(image2_path):
        return 0.0
        
    try:
        img1 = Image.open(image1_path).convert("L").resize((800, 600))
        img2 = Image.open(image2_path).convert("L").resize((800, 600))
        
        pixels1 = list(img1.getdata())
        pixels2 = list(img2.getdata())
        
        total_pixels = len(pixels1)
        accumulated_diff = 0
        
        for i in range(total_pixels):
            accumulated_diff += abs(pixels1[i] - pixels2[i])
            
        avg_diff = accumulated_diff / total_pixels
        # Convert average difference (0-255) to a similarity score (0-100)
        similarity = 100.0 - ((avg_diff / 255.0) * 100.0)
        return similarity
    except Exception as e:
        print(f"Error comparing screenshots: {e}")
        return 0.0

def analyze_defacement(
    baseline_html: str,
    current_html: str,
    baseline_title: str,
    current_title: str,
    similarity_score: float,
    threshold: float = 98.0
) -> Dict[str, Any]:
    """
    Examines DOM, title, visual similarity, keywords, and injected scripts.
    Returns audit findings and defacement status decision.
    """
    findings = []
    defaced = False
    
    # 1. Check title changes
    if baseline_title != current_title:
        findings.append(f"Title changed from '{baseline_title}' to '{current_title}'")
        # Radical title changes trigger defacement warnings
        if any(kw in current_title.lower() for kw in DEFACEMENT_KEYWORDS):
            defaced = True
            findings.append("Defacement keyword detected in the HTML title.")

    # 2. Check visual difference
    if similarity_score < threshold:
        findings.append(f"Visual similarity is {similarity_score:.2f}%, which is below threshold of {threshold}%")
        if similarity_score < 85.0:  # Major visual rewrite
            defaced = True
            findings.append("Drastic visual layout change detected.")

    # 3. Check for defacement keywords in HTML text
    # Clean tags to inspect page text content
    clean_text = re.sub(r"<[^>]+>", " ", current_html).lower()
    detected_kws = [kw for kw in DEFACEMENT_KEYWORDS if kw in clean_text]
    
    # If baseline didn't contain them but current does
    clean_baseline_text = re.sub(r"<[^>]+>", " ", baseline_html).lower()
    new_kws = [kw for kw in detected_kws if kw not in clean_baseline_text]
    
    if new_kws:
        defaced = True
        findings.append(f"Suspicious defacement keywords injected: {', '.join(new_kws)}")

    # 4. Check for inline script or script source changes
    # Simple regex to check counts of script tags
    baseline_scripts = re.findall(r"<script", baseline_html, re.IGNORECASE)
    current_scripts = re.findall(r"<script", current_html, re.IGNORECASE)
    if len(current_scripts) > len(baseline_scripts) + 5:
        findings.append(f"High volume of new script tags detected (Baseline: {len(baseline_scripts)}, Current: {len(current_scripts)})")

    # Simple status decision
    status = "DEFACED" if defaced else ("WARNING" if len(findings) > 0 else "HEALTHY")
    
    return {
        "status": status,
        "is_defaced": defaced,
        "visual_similarity": similarity_score,
        "findings": findings
    }
