import httpx
from typing import Dict, Any, Optional
from app.config import settings

def analyze_vulnerabilities_with_ai(
    scan_results: Dict[str, Any],
    defacement_results: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Acts as a Virtual Security Analyst. Communicates directly with the configured LLM API (BYOK).
    Parses findings, generates threat scoring (0-10), prioritizes risks, and outputs step-by-step
    remediation guides.
    
    Strict Rule: No mock strings. If the key is missing or calls fail, return a descriptive error.
    """
    
    if not settings.LLM_API_KEY:
        return {
            "success": False,
            "error": "LLM_API_KEY is not configured in the environment variables. Please add your key to proceed."
        }

    # Construct the analyst prompt
    prompt = f"""
You are a Senior Cyber Security Architect and Virtual Security Analyst.
Analyze the following vulnerability and defacement scanning data for the website: {scan_results.get('target_url')}.

=== VULNERABILITY SCAN RESULTS ===
Resolved IP: {scan_results.get('resolved_ip')}
SSL Certificate Status: {scan_results.get('ssl_report', {})}
Security Headers Assessment: {scan_results.get('header_report', {})}
Port Scan: {scan_results.get('port_report', {})}
Software/Banners Exposed: {scan_results.get('tech_report', {})}
Initial Severity Score (Base calculation): {scan_results.get('severity_score')}
    """

    if defacement_results:
        prompt += f"""
=== VISUAL & CONTENT DEFACEMENT RESULTS ===
Status: {defacement_results.get('status')}
Visual Similarity to Baseline: {defacement_results.get('visual_similarity')}%
Is Defaced Decision: {defacement_results.get('is_defaced')}
Detailed Defacement Findings: {defacement_results.get('findings')}
        """

    prompt += """
Please provide your analysis in the following structured JSON format. Return ONLY the raw JSON block, do not wrap it in markdown block tags like ```json.
{
  "threat_level": "CRITICAL" | "HIGH" | "MEDIUM" | "LOW",
  "threat_score": <float between 0.0 and 10.0>,
  "risk_prioritization": [
    {
      "finding": "Short name of vulnerability",
      "severity": "CRITICAL" | "HIGH" | "MEDIUM" | "LOW",
      "impact": "Brief impact description"
    }
  ],
  "remediation_plan_markdown": "Markdown string containing a step-by-step remediation guide. Include configuration snippets (e.g. Nginx/Apache configs for headers, commands to renew SSL, firewall rules to block ports, or patch codes for script injection)."
}
"""

    try:
        # Route to provider
        provider = settings.LLM_PROVIDER.lower()
        model = settings.LLM_MODEL
        
        if provider == "gemini":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={settings.LLM_API_KEY}"
            payload = {
                "contents": [{
                    "parts": [{"text": prompt}]
                }],
                "generationConfig": {
                    "responseMimeType": "application/json"
                }
            }
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                result_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                
        elif provider == "openai":
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": f"Bearer {settings.LLM_API_KEY}"}
            payload = {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "response_format": {"type": "json_object"}
            }
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                result_text = resp.json()["choices"][0]["message"]["content"]
                
        elif provider == "anthropic":
            url = "https://api.anthropic.com/v1/messages"
            headers = {
                "x-api-key": settings.LLM_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            }
            payload = {
                "model": model,
                "max_tokens": 4096,
                "messages": [{"role": "user", "content": prompt}]
            }
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                result_text = resp.json()["content"][0]["text"]
        else:
            return {
                "success": False,
                "error": f"Unsupported LLM provider: {provider}"
            }

        # Parse LLM JSON output
        import json
        # Clean potential markdown wrapping if present
        clean_text = result_text.strip()
        if clean_text.startswith("```"):
            # Strip first and last lines
            lines = clean_text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines[-1].startswith("```"):
                lines = lines[:-1]
            clean_text = "\n".join(lines).strip()
            
        ai_data = json.loads(clean_text)
        return {
            "success": True,
            "data": ai_data
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"LLM API integration request failed: {str(e)}"
        }
