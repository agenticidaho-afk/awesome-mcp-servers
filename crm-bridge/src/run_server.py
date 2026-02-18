#!/usr/bin/env python3
"""Entrypoint that logs immediately so Railway shows output before any imports."""
import sys
import os

# Log first, before any app code (flush so Railway captures it)
def log(msg: str) -> None:
    print(msg, flush=True)
    sys.stderr.write(msg + "\n")
    sys.stderr.flush()

log("CRM: entrypoint starting")
log(f"CRM: PORT={os.environ.get('PORT', 'not set')}")
log("CRM: importing crm_http...")

try:
    import crm_http
    log("CRM: starting server...")
    crm_http.main()
except Exception as e:
    log(f"CRM: FATAL {type(e).__name__}: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
