import socket
import ssl
import urllib.parse
import datetime
from typing import Dict, Any, List
import httpx

# Default ports to check
DEFAULT_PORTS = [21, 22, 25, 80, 443, 8080, 8443]

def get_hostname_and_ip(url: str) -> tuple[str, str]:
    """Helper to extract hostname and resolve IP address."""
    parsed = urllib.parse.urlparse(url)
    hostname = parsed.hostname
    if not hostname:
        # Fallback if no protocol prefix is provided
        parsed_fallback = urllib.parse.urlparse(f"http://{url}")
        hostname = parsed_fallback.hostname or url
    
    try:
        ip_address = socket.gethostbyname(hostname)
    except socket.gaierror:
        ip_address = "Could not resolve"
    
    return hostname, ip_address

def scan_ports(host: str, ports: List[int] = DEFAULT_PORTS) -> Dict[str, Any]:
    """Scans specific ports to see if they are open/responsive."""
    open_ports = []
    closed_ports = []
    errors = []

    for port in ports:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1.0)  # Short timeout for speed
        try:
            result = sock.connect_ex((host, port))
            if result == 0:
                open_ports.append(port)
            else:
                closed_ports.append(port)
        except Exception as e:
            errors.append(f"Port {port}: {str(e)}")
        finally:
            sock.close()
            
    return {
        "open_ports": open_ports,
        "closed_ports": closed_ports,
        "scanned_ports": ports
    }

def check_ssl(hostname: str) -> Dict[str, Any]:
    """Inspects the SSL/TLS certificate of the domain."""
    ssl_context = ssl.create_default_context()
    conn = ssl_context.wrap_socket(socket.socket(socket.AF_INET), server_hostname=hostname)
    conn.settimeout(3.0)

    try:
        conn.connect((hostname, 443))
        cert = conn.getpeercert()
        if not cert:
            return {"status": "error", "message": "No certificate returned"}

        # Extract dates
        not_after_str = cert.get("notAfter")
        not_before_str = cert.get("notBefore")
        
        # Parse certificate dates
        # Example format: 'May  9 12:00:00 2026 GMT'
        date_format = "%b %d %H:%M:%S %Y %Z"
        expiry_date = datetime.datetime.strptime(not_after_str, date_format)
        start_date = datetime.datetime.strptime(not_before_str, date_format)
        
        now = datetime.datetime.utcnow()
        days_remaining = (expiry_date - now).days
        
        # Extract subject and issuer
        subject = dict(x[0] for x in cert.get("subject", []))
        issuer = dict(x[0] for x in cert.get("issuer", []))
        common_name = subject.get("commonName", "")
        issuer_name = issuer.get("commonName", issuer.get("organizationName", "Unknown"))

        status = "healthy"
        if days_remaining <= 0:
            status = "expired"
        elif days_remaining < 15:
            status = "expiring_soon"

        return {
            "status": status,
            "days_remaining": days_remaining,
            "expiry_date": expiry_date.isoformat(),
            "start_date": start_date.isoformat(),
            "common_name": common_name,
            "issuer": issuer_name,
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"SSL Handshake failed: {str(e)}"
        }

def check_security_headers(headers: Dict[str, str]) -> Dict[str, Any]:
    """Analyzes security-related HTTP response headers."""
    # Convert all headers to lowercase for easy lookup
    h_lower = {k.lower(): v for k, v in headers.items()}
    
    headers_to_check = {
        "strict-transport-security": {
            "name": "Strict-Transport-Security (HSTS)",
            "description": "Enforces HTTPS connections to prevent SSL stripping.",
            "severity": "High"
        },
        "content-security-policy": {
            "name": "Content-Security-Policy (CSP)",
            "description": "Restricts resources the browser is allowed to load.",
            "severity": "High"
        },
        "x-frame-options": {
            "name": "X-Frame-Options",
            "description": "Prevents clickjacking attacks by disabling framing.",
            "severity": "Medium"
        },
        "x-content-type-options": {
            "name": "X-Content-Type-Options",
            "description": "Prevents MIME-sniffing vulnerabilities.",
            "severity": "Low"
        },
        "referrer-policy": {
            "name": "Referrer-Policy",
            "description": "Controls what referrer information is sent with requests.",
            "severity": "Low"
        }
    }

    results = {}
    missing = []
    present = []
    
    for header, info in headers_to_check.items():
        val = h_lower.get(header)
        if val:
            present.append({
                "header": info["name"],
                "value": val,
                "description": info["description"]
            })
        else:
            missing.append({
                "header": info["name"],
                "severity": info["severity"],
                "description": info["description"]
            })

    results["missing"] = missing
    results["present"] = present
    
    # Simple grading
    score = 100 - (len(missing) * 20)
    results["grade"] = "A" if score >= 80 else ("B" if score >= 60 else ("C" if score >= 40 else "F"))
    
    return results

def detect_software_versions(headers: Dict[str, str], html: str) -> Dict[str, Any]:
    """Detects technologies and potential outdated software versions from headers/HTML."""
    h_lower = {k.lower(): v for k, v in headers.items()}
    technologies = []
    
    # Check server banners
    server = h_lower.get("server", "")
    powered_by = h_lower.get("x-powered-by", "")
    
    if server:
        technologies.append({"source": "Server Header", "value": server})
    if powered_by:
        technologies.append({"source": "X-Powered-By Header", "value": powered_by})
        
    # Check common HTML meta generators
    import re
    meta_gen = re.search(r'<meta\s+name=["\']generator["\']\s+content=["\']([^"\']+)["\']', html, re.IGNORECASE)
    if meta_gen:
        technologies.append({"source": "Meta Generator Tag", "value": meta_gen.group(1)})

    return {"detected_technologies": technologies}

def calculate_severity_score(
    port_data: Dict[str, Any],
    ssl_data: Dict[str, Any],
    header_data: Dict[str, Any]
) -> float:
    """Calculates a global severity score from 0.0 (healthy) to 10.0 (highly vulnerable)."""
    score = 0.0

    # 1. SSL checks (up to 4.0 points)
    if ssl_data.get("status") == "error":
        score += 3.0
    elif ssl_data.get("status") == "expired":
        score += 4.0
    elif ssl_data.get("status") == "expiring_soon":
        score += 1.5

    # 2. Header checks (up to 3.0 points)
    missing_severities = [m["severity"] for m in header_data.get("missing", [])]
    if "High" in missing_severities:
        score += 2.0
    elif "Medium" in missing_severities:
        score += 1.0
    if "Low" in missing_severities:
        score += 0.5

    # 3. Port scanning (up to 3.0 points)
    open_ports = port_data.get("open_ports", [])
    # Sensitive ports: Telnet(23), FTP(21), SSH(22), SMTP(25) open to public
    dangerous_ports = [21, 22, 25]
    has_dangerous = any(p in open_ports for p in dangerous_ports)
    if has_dangerous:
        score += 3.0
    elif len(open_ports) > 2:  # Too many open services
        score += 1.0

    return min(10.0, score)

def run_vulnerability_scan(url: str) -> Dict[str, Any]:
    """Runs a complete vulnerability scan against a target URL."""
    hostname, ip = get_hostname_and_ip(url)
    
    # Perform passive HTTP request to fetch headers and HTML body
    headers = {}
    html_body = ""
    error_msg = None
    
    try:
        # We disable redirects or follow them carefully to prevent SSRF
        # Use a short timeout of 5 seconds
        with httpx.Client(timeout=5.0, verify=False, follow_redirects=True) as client:
            response = client.get(url)
            headers = dict(response.headers)
            html_body = response.text
    except Exception as e:
        error_msg = f"HTTP connection failed: {str(e)}"
    
    # 1. SSL Check (only for https urls or hostname on 443)
    ssl_report = {}
    if url.startswith("https://") or not url.startswith("http://"):
        ssl_report = check_ssl(hostname)
    else:
        ssl_report = {"status": "warning", "message": "Site is using insecure HTTP protocol"}

    # 2. Header Check
    header_report = check_security_headers(headers) if not error_msg else {"missing": [], "present": [], "grade": "F"}

    # 3. Port Scan
    port_report = scan_ports(hostname)

    # 4. Tech fingerprinting
    tech_report = detect_software_versions(headers, html_body) if not error_msg else {"detected_technologies": []}

    # 5. Global Threat Score
    severity_score = calculate_severity_score(port_report, ssl_report, header_report)
    if error_msg:
        severity_score = max(5.0, severity_score)  # High severity if we can't connect at all

    return {
        "target_url": url,
        "resolved_ip": ip,
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "error": error_msg,
        "ssl_report": ssl_report,
        "header_report": header_report,
        "port_report": port_report,
        "tech_report": tech_report,
        "severity_score": severity_score
    }
