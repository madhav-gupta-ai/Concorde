"""Entry point of the Vercel copy of the site: the same server as backend/v1/main.py, unchanged.

Deploy from the repo root:  npx vercel deploy --prod      (once before: npx vercel login)
.vercelignore lists what is uploaded; pyproject.toml names this file and the two packages to install;
vercel.json tells Vercel the project is a FastAPI app (it is not detected on a project made beforehand).

What differs from the laptop server:
- The database is a file in /tmp, the only folder a Vercel function may write to. It is seeded again each
  time Vercel starts a new instance, so notes and ratings added by visitors last only as long as the instance.
- The grouper and the engine are the stubs (grouping/ needs torch, which is too large for a function).
- The demo controls (/v1/admin/*) answer 403, as they do through the tunnel.
"""
import os
import random

os.environ.setdefault("CONCORDE_DB", "/tmp/concorde.db")
random.seed(2026)  # every instance draws the same simulated ratings when it seeds, so they show the same tallies

from backend.v1.main import app  # noqa: E402, F401
