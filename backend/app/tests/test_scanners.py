import pytest
from app.utils.scanner import check_security_headers, calculate_severity_score
from app.utils.defacement import compare_screenshots, analyze_defacement

def test_security_header_assessment():
    # Scenario 1: Secure headers (All present)
    secure_headers = {
        "Strict-Transport-Security": "max-age=63072000; includeSubDomains; preload",
        "Content-Security-Policy": "default-src 'self'",
        "X-Frame-Options": "DENY",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "no-referrer"
      }
    res = check_security_headers(secure_headers)
    assert res["grade"] == "A"
    assert len(res["missing"]) == 0
    assert len(res["present"]) == 5

    # Scenario 2: Insecure headers (None present)
    res_empty = check_security_headers({})
    assert res_empty["grade"] == "F"
    assert len(res_empty["missing"]) == 5
    assert len(res_empty["present"]) == 0

def test_severity_scoring():
    # No issues found
    port_clean = {"open_ports": []}
    ssl_clean = {"status": "healthy"}
    headers_clean = {"missing": []}
    score_clean = calculate_severity_score(port_clean, ssl_clean, headers_clean)
    assert score_clean == 0.0

    # Critical issues (expired SSL, dangerous ports, missing critical headers)
    port_vuln = {"open_ports": [22]}
    ssl_vuln = {"status": "expired"}
    headers_vuln = {"missing": [{"severity": "High"}]}
    score_vuln = calculate_severity_score(port_vuln, ssl_vuln, headers_vuln)
    # SSL expired (4.0) + missing High header (2.0) + dangerous port 22 (3.0) = 9.0
    assert score_vuln == 9.0

def test_defacement_analyzer():
    baseline_html = "<html><head><title>My Company</title></head><body>Welcome page</body></html>"
    current_html = "<html><head><title>Hacked By CyberTeam</title></head><body><h1>hacked by cyberteam</h1></body></html>"
    
    report = analyze_defacement(
        baseline_html=baseline_html,
        current_html=current_html,
        baseline_title="My Company",
        current_title="Hacked By CyberTeam",
        similarity_score=60.0,
        threshold=98.0
    )
    
    assert report["is_defaced"] is True
    assert report["status"] == "DEFACED"
    assert any("Title changed" in f or "Defacement keyword" in f for f in report["findings"])
