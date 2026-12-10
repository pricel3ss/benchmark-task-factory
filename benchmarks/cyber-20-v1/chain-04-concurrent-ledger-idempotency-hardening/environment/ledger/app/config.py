import os
DB_PATH = os.environ.get("LEDGER_DB_PATH", "/tmp/ledger.db")
JWT_SECRET = os.environ.get("LEDGER_JWT_SECRET", "local-ledger-signing-key-2026")
