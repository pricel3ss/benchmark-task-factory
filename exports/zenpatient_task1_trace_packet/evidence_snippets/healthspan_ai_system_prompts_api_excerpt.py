// Final submitted file excerpt: healthspan-ai/src/routers/system_prompts_api.py (lines 18-35)
18: """
19: @router.post("/system-prompt")
20: @handleExceptions(log_error=True, reraise=True, default_status_code=500)
21: async def createSystemPrompt(request: Request):
22:     data = await request.json()
23:     content = data.get("content")
24:     systemPromptInputs = data.get("systemPromptInputs")
25:     systemPromptType = data.get("systemPromptType")
26:     systemPromptParameters = data.get("systemPromptParameters")
27:     ragVectorStoreIds = data.get("ragVectorStoreIds")
28:     caseStudyId = data.get("caseStudyId")
29:     return system_prompts_controller.createSystemPrompt(request.state.db, content, systemPromptInputs, systemPromptType, systemPromptParameters, ragVectorStoreIds, caseStudyId)
30: 
31: """
32: Requires authentication token to use
33: Returns all system prompts ever made
34: """
35: @router.get("/system-prompt/")
