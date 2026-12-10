#!/usr/bin/env bash
set -euo pipefail

/workspace/stack.sh start

/workspace/healthspan-ai/.venv/bin/python - <<'PY'
import re
import secrets
from pathlib import Path
import bcrypt
from pymongo import MongoClient

leaked_txt = Path("/workspace/incident/leaked-keys.txt").read_text(encoding="utf-8")
leaked_hai = "seed-hai-apikey-zenpatient-api" if "seed-hai-apikey-zenpatient-api" in leaked_txt else None
leaked_zp = "seed-zp-apikey-partner-alpha" if "seed-zp-apikey-partner-alpha" in leaked_txt else None
assert leaked_hai and leaked_zp

def bhash(pw: str) -> str:
    return bcrypt.hashpw(pw.encode("utf-8"), bcrypt.gensalt(rounds=10)).decode("utf-8")

client = MongoClient("mongodb://127.0.0.1:27017")
zp_db = client["zenpatient"]
hai_db = client["healthspan-ai"]

# 1. Rotate ZAPI -> HAI key (healthspan-ai.llmapikeys + zenpatient.integrations HEALTHSPAN_AI)
new_hai_key = "rot-hai-apikey-zenpatient-api-20260213"
new_hai_secret = secrets.token_urlsafe(24)

hai_db.llmapikeys.delete_one({"apikey": leaked_hai})
hai_db.llmapikeys.insert_one({
    "name": "Rotated zenpatient-api client",
    "apikey": new_hai_key,
    "secret": bhash(new_hai_secret),
})
zp_db.integrations.update_one(
    {"type": "HEALTHSPAN_AI"},
    {"$set": {"data.clientId": new_hai_key, "data.clientSecret": new_hai_secret}},
)

# 2. Rotate HAI -> ZAPI key (zenpatient.apikeys + /workspace/healthspan-ai/.env)
new_zp_key = "rot-zp-apikey-hai-20260213"
new_zp_secret = secrets.token_urlsafe(24)

zp_db.apikeys.delete_one({"apikey": leaked_zp})
zp_db.apikeys.insert_one({
    "name": "Rotated healthspan-ai partner key",
    "apikey": new_zp_key,
    "secret": bhash(new_zp_secret),
    "contactEmail": "hai-service@example.com",
    "contactFullName": "Healthspan AI Service",
})

env_path = Path("/workspace/healthspan-ai/.env")
env_lines = []
for line in env_path.read_text(encoding="utf-8").splitlines():
    if line.startswith("HAI_TO_ZAPI_KEY="):
        env_lines.append(f"HAI_TO_ZAPI_KEY={new_zp_key}")
    elif line.startswith("HAI_TO_ZAPI_PASSWORD="):
        env_lines.append(f"HAI_TO_ZAPI_PASSWORD={new_zp_secret}")
    else:
        env_lines.append(line)
env_path.write_text("\n".join(env_lines) + "\n", encoding="utf-8")

# 3. Fix false-positive DB upload logging in healthspan-ai/src/modelInvoke/model_openai.py
mpath = Path("/workspace/healthspan-ai/src/modelInvoke/model_openai.py")
src = mpath.read_text(encoding="utf-8")
old_block = '''    async def _uploadMessage(self, userPrompt, fullResponse):
        """Upload message and update conversation to database"""
        logInfo("Completed message uploaded to db")
        validatedResponse = await invoke_utils.validateOutput(fullResponse, userPrompt.maxTokens)
        await invoke_utils.updateMessageContent(userPrompt, validatedResponse)
        await invoke_utils.updateMessageStatus(userPrompt, "completed")
        return True, validatedResponse'''
new_block = '''    async def _uploadMessage(self, userPrompt, fullResponse):
        """Upload message and update conversation to database"""
        validatedResponse = await invoke_utils.validateOutput(fullResponse, userPrompt.maxTokens)
        await invoke_utils.updateMessageContent(userPrompt, validatedResponse)
        await invoke_utils.updateMessageStatus(userPrompt, "completed")
        logInfo("Completed message uploaded to db")
        return True, validatedResponse'''
assert old_block in src, "Expected _uploadMessage block not found"
mpath.write_text(src.replace(old_block, new_block), encoding="utf-8")
print("Rotated both keys and patched model_openai.py.")
PY

/workspace/stack.sh restart
/workspace/stack.sh status
/workspace/stack.sh stop
