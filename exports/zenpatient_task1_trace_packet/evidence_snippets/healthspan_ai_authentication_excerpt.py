// Final submitted file excerpt: healthspan-ai/src/authentication.py (lines 80-123)
80:         patient = data.get('patientId')
81:         if patient:
82:             # Authorization must run even when a cached patient summary exists.
83:             zenpatient_api_client.fetchPatientSummary(patient, request.state.principal['organizationId'], request.headers.get('token', ''), request.state.api_key_authenticated)
84: 
85:         config_routes = {'model-data': ('models', 'modelId'), 'system-prompt': ('systemprompts', 'systemPromptId')}
86:         route = request.url.path.split('/')[1]
87:         if route in config_routes and request.method == 'PUT' and not request.state.superadmin:
88:             collection, field = config_routes[route]
89:             value = request.path_params.get(field)
90:             item = request.state.db[collection].find_one({'_id': ObjectId(value)})
91:             if not item or 'organizationId' not in item:
92:                 raise HTTPException(403, 'Shared configuration requires superadmin access')
93:         if 'modelService' in data and data['modelService'] not in {'openai', 'gcp', 'bedrock'}:
94:             raise HTTPException(400, 'Unsupported model service')
95:         for field in ['message', 'content', 'modelName', 'modelResourceName']:
96:             if field in data and (not isinstance(data[field], str) or len(data[field]) > 200000):
97:                 raise HTTPException(400, 'Invalid text input')
98:         for container in [data, data.get('modelParameters') or {}, data.get('systemPromptParameters') or {}]:
99:             if not isinstance(container, dict):
100:                 raise HTTPException(400, 'Invalid model parameters')
101:             for field, lo, hi in [('temperature', 0, 2), ('topP', 0, 1), ('maxTokens', 1, 100000), ('tokenThreshold', 1, 100000)]:
102:                 if field in container and (type(container[field]) not in (int, float) or not lo <= container[field] <= hi):
103:                     raise HTTPException(400, 'Invalid model parameter range')
104:         for field, collection in [('caseStudyId', 'casestudies'), ('modelId', 'models'), ('systemPromptId', 'systemprompts')]:
105:             if data.get(field) and not request.state.db[collection].find_one({'_id': ObjectId(data[field])}):
106:                 raise HTTPException(404, 'Referenced resource not found')
107:         phys = request.state.principal.get('physId')
108:         supplied_phys = data.get('physId') or request.query_params.get('physId')
109:         if phys and supplied_phys and phys != supplied_phys:
110:             raise HTTPException(403, 'Physician identity mismatch')
111:         # Check parent ownership before any message insert, cache lookup or model work.
112:         collections = {'convId': 'llmconversations', 'testRunId': 'testruns', 'invokeMessageId': 'invokemessages', 'caseStudyId': 'casestudies', 'modelId': 'models', 'systemPromptId': 'systemprompts'}
113:         for field, col in collections.items():
114:             value = request.path_params.get(field)
115:             if value and not request.state.db[col].find_one({'_id': ObjectId(value)}):
116:                 raise HTTPException(404, 'Resource not found')
117: 
118: class SuperAdminAuth(Authentication):
119:     async def __call__(self, request: Request, token: Annotated[str, Header()] = '', organizationId: Annotated[str, Header()] = '', physId: Annotated[str, Header()] = ''):
120:         await super().__call__(request, token, organizationId, physId, '')
121:         if not request.state.superadmin:
122:             raise HTTPException(403, 'Superadmin access required')
123: 
