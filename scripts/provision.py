"""Provision an API tenant. Tokens are configured separately via environment, never printed."""
import argparse

from app.db import SessionLocal
from app.seed import seed

parser = argparse.ArgumentParser()
parser.add_argument("user_id")
args = parser.parse_args()
with SessionLocal.begin() as session:
    seed(session, args.user_id)
print("Tenant provisioned; configure its token through TENANT_TOKENS.")
