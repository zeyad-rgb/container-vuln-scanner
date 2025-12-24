import time
import subprocess
import json
from datetime import datetime
from database import SessionLocal, ScanResult, init_db

def run_trivy(image_name: str):
    """Run Trivy scan on Docker image"""
    try:
        # Use Trivy directly instead of docker run
        # Note: First run may take longer due to vulnerability DB download (~80MB)
        result = subprocess.run(
                    ["trivy", "image", "--format", "json", image_name],
                    capture_output=True,
                    text=True,
                    timeout=600  # 10 minutes timeout (allows for DB download on first run)
                    )
        if result.returncode != 0:
            print(f"[ERROR] Scanning {image_name}: {result.stderr}", flush=True)
            return None
        return json.loads(result.stdout)
    except subprocess.TimeoutExpired:
        print(f"[ERROR] Scanning {image_name}: Timeout after 5 minutes", flush=True)
        return None
    except json.JSONDecodeError as e:
        print(f"[ERROR] Failed to parse Trivy output for {image_name}: {str(e)}", flush=True)
        return None
    except Exception as e:
        print(f"[EXCEPTION] Scanning {image_name}: {str(e)}", flush=True)
        return None

def parse_trivy_output(data):
    """Parse Trivy JSON output and extract vulnerability counts"""
    critical = high = medium = low = total = 0
    for r in data.get("Results", []):
        for v in r.get("Vulnerabilities", []) or []:
            total += 1
            sev = v.get("Severity", "").lower()
            if sev == "critical":
                critical += 1
            elif sev == "high":
                high += 1
            elif sev == "medium":
                medium += 1
            elif sev == "low":
                low += 1
    return total, critical, high, medium, low

def worker_loop():
    """Main worker loop that processes pending scans"""
    while True:
        db = SessionLocal()
        try:
            # Get all pending scan requests
            pending_scans = db.query(ScanResult).filter(ScanResult.status == "pending").all()
            
            if not pending_scans:
                print("No pending scans. Sleeping 10s...", flush=True)
                time.sleep(10)
                continue

            for scan in pending_scans:
                print(f"Processing scan_id={scan.id} for image={scan.image_name}", flush=True)
                scan.status = "processing"
                db.commit()

                data = run_trivy(scan.image_name)
                if data:
                    total, critical, high, medium, low = parse_trivy_output(data)
                    scan.total_vulnerabilities = total
                    scan.critical_count = critical
                    scan.high_count = high
                    scan.medium_count = medium
                    scan.low_count = low
                    scan.status = "done"
                    scan.scan_date = datetime.utcnow()
                    db.commit()
                    print(f"Scan done for {scan.image_name}: {total} vulnerabilities found (C:{critical} H:{high} M:{medium} L:{low})", flush=True)
                else:
                    scan.status = "failed"
                    db.commit()
                    print(f"Scan failed for {scan.image_name}", flush=True)

        finally:
            db.close()
        # Wait 10 seconds before checking for new pending scans
        time.sleep(10)

if __name__ == "__main__":
    print("Worker started...", flush=True)
    # Initialize database tables
    print("Initializing database...", flush=True)
    init_db()
    print("Database initialized. Starting worker loop...", flush=True)
    worker_loop()
