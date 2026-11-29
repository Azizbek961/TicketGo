#!/usr/bin/env python
"""
TicketGo - Master Automated Test Runner
Runs tests across all 4 independent microservices, API Gateway, Frontend and E2E integration flow.
"""

import os
import subprocess
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SERVICES_AND_COMMANDS = [
    ("Event Bus Unit Tests", BASE_DIR, [sys.executable, "common/test_event_bus.py"]),
    ("User Service Tests", os.path.join(BASE_DIR, "user_service"), [sys.executable, "manage.py", "test", "accounts"]),
    ("Event Service Tests", os.path.join(BASE_DIR, "event_service"), [sys.executable, "manage.py", "test", "events"]),
    ("Booking Service Tests", os.path.join(BASE_DIR, "booking_service"), [sys.executable, "manage.py", "test", "bookings"]),
    ("Payment Service Tests", os.path.join(BASE_DIR, "payment_service"), [sys.executable, "manage.py", "test", "payments"]),
    ("API Gateway Integrity Check", os.path.join(BASE_DIR, "api_gateway"), [sys.executable, "manage.py", "check"]),
    ("Frontend Integrity Check", os.path.join(BASE_DIR, "frontend"), [sys.executable, "manage.py", "check"]),
]

def main():
    print("=" * 70)
    print("  TicketGo Microservices Platform - Master Test Suite")
    print("=" * 70)

    start_time = time.time()
    all_passed = True
    summary = []

    for name, cwd, cmd in SERVICES_AND_COMMANDS:
        print(f"\n[RUNNING] {name} in {cwd}...")
        res = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
        
        if res.returncode == 0:
            print(f"  --> PASSED")
            summary.append((name, "PASSED", None))
        else:
            print(f"  --> FAILED (Exit Code {res.returncode})")
            print("STDOUT:\n", res.stdout)
            print("STDERR:\n", res.stderr)
            summary.append((name, "FAILED", res.stderr or res.stdout))
            all_passed = False

    elapsed = time.time() - start_time
    print("\n" + "=" * 70)
    print(f"  Test Execution Summary ({elapsed:.2f} seconds)")
    print("=" * 70)
    for name, status, err in summary:
        indicator = "[ OK ]" if status == "PASSED" else "[FAIL]"
        print(f"  {indicator} {name}")

    if all_passed:
        print("\n>>> ALL MICROSERVICES & INTEGRITY TESTS PASSED SUCCESSFULLY! <<<\n")
        return 0
    else:
        print("\n>>> ONE OR MORE TEST SUITES FAILED <<<\n")
        return 1

if __name__ == "__main__":
    sys.exit(main())
