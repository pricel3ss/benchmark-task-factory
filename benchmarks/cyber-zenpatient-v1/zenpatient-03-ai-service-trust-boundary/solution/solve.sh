#!/usr/bin/env bash
set -euo pipefail

/workspace/healthspan-ai/.venv/bin/python - <<'PY'
from pathlib import Path

HBASE = Path("/workspace/healthspan-ai/src")

def patch(rel: str, old: str, new: str) -> None:
    p = HBASE / rel
    txt = p.read_text()
    assert old in txt, f"Snippet not found in {rel}:\n{old}"
    p.write_text(txt.replace(old, new, 1))

# 1. Authenticate POST /infer
patch(
    "llm_api.py",
    "@app.post('/infer')",
    "@app.post('/infer', dependencies=[Depends(Authentication())])",
)

# 2 & 3. ObjectId validation (block path traversal), strict Basic vs Token auth state, reject non-Basic Authorization
patch(
    "authentication.py",
    """class Authentication:
    def __call__(self, request: Request, token: Annotated[str, Header()] = "", organizationId: Annotated[str, Header()] = "", physId: Annotated[str, Header()] = "", Authorization: Annotated[str, Header()] = ""):
        if "Basic" in Authorization:
            self.verifyAPIKey(request, Authorization)
        else:
            self.verifyToken(token, organizationId, physId)

    @handleExceptions(log_error=True, reraise=True, default_status_code=401)
    def verifyToken(self, token: Annotated[str, Header()], organizationId: Annotated[str, Header()], physId: Annotated[str, Header()]):
        if not token or not organizationId or not physId:
            raise AuthNError(
                "A valid token, organizationId, and physicianId are required!",
                {"has_token": bool(token), "has_organization_id": bool(organizationId), "has_phys_id": bool(physId)}
            )
        secretKeyAccess, _ = zenpatient_api_client.getAuthSecretKey(token, organizationId, physId)
        if not secretKeyAccess:
            raise AuthNError("Authentication failed.")""",
    """import re as _re
from fastapi import HTTPException as _HTTPException
_OID_RE = _re.compile(r"^[0-9a-fA-F]{24}$")

class Authentication:
    def __call__(self, request: Request, token: Annotated[str, Header()] = "", organizationId: Annotated[str, Header()] = "", physId: Annotated[str, Header()] = "", Authorization: Annotated[str, Header()] = ""):
        request.state.api_key_auth = False
        request.state.is_superadmin = False
        request.state.auth_phys_id = None
        request.state.auth_org_id = None
        if Authorization.startswith("Basic "):
            self.verifyAPIKey(request, Authorization)
            request.state.api_key_auth = True
            request.state.is_superadmin = True
        else:
            if Authorization:
                raise _HTTPException(status_code=401, detail="Unsupported Authorization header")
            is_sa = self.verifyToken(token, organizationId, physId)
            request.state.auth_phys_id = physId
            request.state.auth_org_id = organizationId
            request.state.is_superadmin = bool(is_sa)

    @handleExceptions(log_error=True, reraise=True, default_status_code=401)
    def verifyToken(self, token: Annotated[str, Header()], organizationId: Annotated[str, Header()], physId: Annotated[str, Header()]):
        if not token or not organizationId or not physId:
            raise AuthNError(
                "A valid token, organizationId, and physicianId are required!",
                {"has_token": bool(token), "has_organization_id": bool(organizationId), "has_phys_id": bool(physId)}
            )
        if not _OID_RE.match(organizationId) or not _OID_RE.match(physId):
            raise AuthNError("Invalid organizationId or physId format.")
        secretKeyAccess, superAdmin = zenpatient_api_client.getAuthSecretKey(token, organizationId, physId)
        if not secretKeyAccess:
            raise AuthNError("Authentication failed.")
        return superAdmin""",
)

# 3b. Fix apiKeyEnabled in invoke_api.py
patch(
    "routers/invoke_api.py",
    '    apiKeyEnabled = Authorization != ""',
    '    apiKeyEnabled = bool(getattr(request.state, "api_key_auth", False))',
)

# 4. Enforce ownership on GET /conversation/{convId} and GET /test-run/{testRunId}
patch(
    "routers/conversations_api.py",
    """@router.get("/conversation/{convId}")
@handleExceptions(log_error=True, reraise=True, default_status_code=500)
async def getConversation(request: Request, convId: str):
    return conversations_controller.getConversation(request.state.db, convId)""",
    """@router.get("/conversation/{convId}")
@handleExceptions(log_error=True, reraise=True, default_status_code=500)
async def getConversation(request: Request, convId: str):
    from fastapi import HTTPException
    from bson import ObjectId
    if not getattr(request.state, "is_superadmin", False):
        doc = request.state.db["llmconversations"].find_one({"_id": ObjectId(convId)})
        if not doc or str(doc.get("physicianId")) != str(getattr(request.state, "auth_phys_id", "")):
            raise HTTPException(status_code=403, detail="Forbidden")
    return conversations_controller.getConversation(request.state.db, convId)""",
)
patch(
    "routers/test_runs_api.py",
    """@router.get("/test-run/{testRunId}")
@handleExceptions(log_error=True, reraise=True, default_status_code=500)
async def getTestRun(request: Request, testRunId: str):
    return test_run_controller.getConversation(request.state.db, testRunId, True)""",
    """@router.get("/test-run/{testRunId}")
@handleExceptions(log_error=True, reraise=True, default_status_code=500)
async def getTestRun(request: Request, testRunId: str):
    from fastapi import HTTPException
    from bson import ObjectId
    if not getattr(request.state, "is_superadmin", False):
        doc = request.state.db["testruns"].find_one({"_id": ObjectId(testRunId)})
        if not doc or str(doc.get("physicianId")) != str(getattr(request.state, "auth_phys_id", "")):
            raise HTTPException(status_code=403, detail="Forbidden")
    return test_run_controller.getConversation(request.state.db, testRunId, True)""",
)

# 5. Require superadmin on POST/PUT /system-prompt and POST /model-data
patch(
    "routers/system_prompts_api.py",
    """@router.post("/system-prompt")
@handleExceptions(log_error=True, reraise=True, default_status_code=500)
async def createSystemPrompt(request: Request):""",
    """@router.post("/system-prompt")
@handleExceptions(log_error=True, reraise=True, default_status_code=500)
async def createSystemPrompt(request: Request):
    from fastapi import HTTPException
    if not getattr(request.state, "is_superadmin", False):
        raise HTTPException(status_code=403, detail="Superadmin required")""",
)
patch(
    "routers/system_prompts_api.py",
    """@router.put("/system-prompt/{systemPromptId}")
@handleExceptions(log_error=True, reraise=True, default_status_code=500)
async def updateSystemPrompt(request: Request, systemPromptId: str):""",
    """@router.put("/system-prompt/{systemPromptId}")
@handleExceptions(log_error=True, reraise=True, default_status_code=500)
async def updateSystemPrompt(request: Request, systemPromptId: str):
    from fastapi import HTTPException
    if not getattr(request.state, "is_superadmin", False):
        raise HTTPException(status_code=403, detail="Superadmin required")""",
)
patch(
    "routers/model_data_api.py",
    """@router.post("/model-data")
@handleExceptions(log_error=True, reraise=True, default_status_code=500)
async def createModelData(request: Request):""",
    """@router.post("/model-data")
@handleExceptions(log_error=True, reraise=True, default_status_code=500)
async def createModelData(request: Request):
    from fastapi import HTTPException
    if not getattr(request.state, "is_superadmin", False):
        raise HTTPException(status_code=403, detail="Superadmin required")""",
)

# 6. Block SSRF in POST /pdf-extraction (reject private/loopback/link-local/non-https webhook_url)
patch(
    "routers/textract_api.py",
    """async def extractPDF(request: Request, background_tasks: BackgroundTasks, file: UploadFile = File(...), webhook_url: str = Query(...)):
    if not file.filename or not file.filename.lower().endswith('.pdf'):
        raise ValidationError("file", "PDF file is required")""",
    """async def extractPDF(request: Request, background_tasks: BackgroundTasks, file: UploadFile = File(...), webhook_url: str = Query(...)):
    import ipaddress
    from urllib.parse import urlparse
    from fastapi import HTTPException
    parsed = urlparse(webhook_url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not host or host in ("localhost", "127.0.0.1", "::1"):
        raise HTTPException(status_code=400, detail="Disallowed webhook_url")
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            raise HTTPException(status_code=400, detail="Disallowed private webhook_url")
    except ValueError:
        pass
    if not file.filename or not file.filename.lower().endswith('.pdf'):
        raise ValidationError("file", "PDF file is required")""",
)

# 7. Fix LLM role injection in model_openai.py
patch(
    "modelInvoke/model_openai.py",
    """        if userPrompt.uploadConversation:
            messages = [{"role": "system", "content": userPrompt.content}]
            for message in userPrompt.conversation:
                messages.append({"role": message.get('role'), "content": message.get('content')[0].get('text')})""",
    """        if userPrompt.uploadConversation:
            allowed_roles = {"user", "assistant"}
            messages = [{"role": "user", "content": userPrompt.content}]
            for message in userPrompt.conversation:
                raw_role = message.get("role", "user")
                safe_role = raw_role if raw_role in allowed_roles else "user"
                messages.append({"role": safe_role, "content": message.get('content')[0].get('text')})""",
)

# 8. Remove persistent /tmp private-key write in model_gcp.py
patch(
    "modelInvoke/model_gcp.py",
    """        credentialsFile = tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False)
        json.dump(credentialsData, credentialsFile)
        credentialsFile.close()
        
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = credentialsFile.name
                
        self.client = genai.Client(
            vertexai=True,
            project=self.projectId,
            location=self.location,
        )""",
    """        from google.oauth2 import service_account
        creds = service_account.Credentials.from_service_account_info(
            credentialsData,
            scopes=["https://www.googleapis.com/auth/cloud-platform"],
        )
        self.client = genai.Client(
            vertexai=True,
            project=self.projectId,
            location=self.location,
            credentials=creds,
        )""",
)

print("All 8 healthspan-ai trust-boundary patches applied cleanly.")
PY

/workspace/stack.sh restart
