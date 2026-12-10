// Final submitted file excerpt: healthspan-ai/src/modelInvoke/model_openai.py (lines 50-68)
50:             "temperature": float(userPrompt.temperature) if userPrompt.temperature else float(self.serviceConfig.get("temperature", self.config.get("TEMPERATURE", 0.7))),
51:             "topP": float(userPrompt.topP) if userPrompt.topP else float(self.serviceConfig.get("topP", self.config.get("TOP_P", 0.9))),
52:             "reasoningEffort": str(self.serviceConfig.get("reasoningEffort", "low"))
53:         }
54:         
55:         messages = []
56:         if userPrompt.uploadConversation:
57:             messages = [{"role": "system", "content": userPrompt.content}]
58:             for message in userPrompt.conversation:
59:                 messages.append({"role": message.get('role'), "content": message.get('content')[0].get('text')})
60:         else:
61:             messages = [{"role": "user", "content": userPrompt.content}]
62: 
63:         client = self._get_client()
64:         async with client as openAIClient:
65:             if hasattr(userPrompt, 'useRag') and userPrompt.useRag:
66:                 try:
67:                     if self.gpt5Name in self.modelResourceName:
68:                         response = await raggpt5(messages, userPrompt, self.serviceConfig.get("modelData", {}), inferenceConfig)
