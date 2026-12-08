"""RQ worker entrypoint (Redis-backed in production; in-memory build runs jobs inline via threads).
Usage: python -m rq worker --url redis://localhost:6379/0  (requires redis + rq installed)
Cleanup loop: python worker.py cleanup
"""
import sys, time
from app.storage import cleanup_expired

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "cleanup":
    while True:
        n = cleanup_expired()
        print(f"cleanup: removed {n} expired job dirs", flush=True)
        time.sleep(3600)
