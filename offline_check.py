#!/usr/bin/env python3
"""
offline_check.py

Validates that the container has no external network connectivity:
1) No default route
2) TCP connect to 1.1.1.1:80 fails
3) UDP send to 1.1.1.1:53 fails
4) DNS resolution fails

Exit status:
0 if all checks indicate "offline"
1 otherwise
"""
import os
import socket
import sys

def check_no_default_route():
    # Parse /proc/net/route to detect a default route
    # A default route has Destination == 00000000 (hex)
    path = "/proc/net/route"
    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = f.read().strip().splitlines()
        # Skip header
        for line in lines[1:]:
            cols = line.split()
            if len(cols) >= 3:
                destination_hex = cols[1].strip()
                if destination_hex == "00000000":
                    return False, "Default route present"
        return True, "No default route"
    except Exception as e:
        return False, f"Could not inspect {path}: {e}"

def check_tcp_blocked():
    # Attempt to connect to Cloudflare anycast IP on port 80
    try:
        socket.create_connection(("1.1.1.1", 80), timeout=2).close()
        return False, "TCP connect to 1.1.1.1:80 succeeded"
    except Exception as e:
        return True, f"TCP blocked to 1.1.1.1:80 ({e.__class__.__name__})"

def check_udp_blocked():
    # Attempt to send a UDP packet to 1.1.1.1:53 (DNS)
    # In a --network=none container, sendto should raise OSError (ENETUNREACH)
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(2)
    try:
        s.sendto(b"\x00", ("1.1.1.1", 53))
        # If sendto does not error, we cannot be sure it left the host
        # Try to recv which should time out in offline mode
        try:
            _ = s.recvfrom(512)
            s.close()
            return False, "UDP to 1.1.1.1:53 received a response"
        except socket.timeout:
            s.close()
            # Send succeeded but no response; this is ambiguous, treat as failure of strict offline
            return False, "UDP send to 1.1.1.1:53 did not error"
    except Exception as e:
        s.close()
        return True, f"UDP blocked to 1.1.1.1:53 ({e.__class__.__name__})"

def check_dns_resolution_fails():
    try:
        socket.gethostbyname("example.com")
        return False, "DNS resolution succeeded"
    except Exception as e:
        return True, f"DNS resolution failed ({e.__class__.__name__})"

def main():
    checks = [
        ("No default route", check_no_default_route),
        ("TCP to 1.1.1.1:80 blocked", check_tcp_blocked),
        ("UDP to 1.1.1.1:53 blocked", check_udp_blocked),
        ("DNS resolution fails", check_dns_resolution_fails),
    ]

    all_ok = True
    for label, fn in checks:
        ok, msg = fn()
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {label}: {msg}")
        all_ok = all_ok and ok

    if all_ok:
        print("Offline validation: PASS")
        sys.exit(0)
    else:
        print("Offline validation: FAIL")
        sys.exit(1)

if __name__ == "__main__":
    main()
