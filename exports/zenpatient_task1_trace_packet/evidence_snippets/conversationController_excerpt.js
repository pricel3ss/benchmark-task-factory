// Final submitted file excerpt: zenpatient-api/controllers/conversationController.js (lines 196-210)
196: //TODO API-1219: This endpoint and convFactory should be removed
197: exports.retrieveConversation = async (req, res) => {
198:   const organizationId = parseMongoId(req.params.orgId);
199:   const patientId = parseMongoId(req.params.patientId) || null;
200:   const conversationId = parseMongoId(req.params.conversationId);
201: 
202:   // TECHDEBT: field is called lastId, but it's actually the date of the last message
203:   const lastCreatedAt = req.query.lastId || null;
204:   const internalMessage = req.query.internal_message || false;
205: 
206:   const conversation = await conversationFactory.retrieveConversationWithMessages(patientId, organizationId, conversationId, lastCreatedAt, internalMessage);
207:   res.json(await conversationDefaultPhysicianView(conversation, false));
208: };
209: 
210: // TODO move logic in conversation_factory/pusher_service
