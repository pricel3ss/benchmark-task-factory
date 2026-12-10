#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
from pathlib import Path

API = Path("/workspace/zenpatient-api")

def patch(rel: str, old: str, new: str) -> None:
    p = API / rel
    txt = p.read_text()
    assert old in txt, f"Target not found in {rel}: {old[:80]}"
    p.write_text(txt.replace(old, new, 1))

# 1, 2, 3, 4. Conversation horizontal IDORs + admin/read RBAC + typing IDOR
patch(
    "routes/conversations.js",
    "router.put('/:orgId/patient/:patientId/conversation/:conversationId/admin/read', auth.required, checkAccess.org_based, conversations_controller.update_admin_conversation_status);",
    "router.put('/:orgId/patient/:patientId/conversation/:conversationId/admin/read', auth.required, checkAccess.physician_only, conversations_controller.update_admin_conversation_status);",
)

patch(
    "controllers/conversationController.js",
    """const conversationFactory = require('../factory/conversationFactory.js');""",
    """const conversationFactory = require('../factory/conversationFactory.js');
const { EntityPossessionValidator } = require('#zp/models/validators/EntityPossessionValidator');""",
)

patch(
    "controllers/conversationController.js",
    """  const conversationId = parseMongoId(req.params.conversationId);
  const conversation = await Conversation.byId(conversationId);
  conversation.patient_read = true;""",
    """  const conversationId = parseMongoId(req.params.conversationId);
  const conversation = await Conversation.byId(conversationId);
  new EntityPossessionValidator(req.sessionUser).validate(conversation);
  conversation.patient_read = true;""",
)

patch(
    "controllers/conversationController.js",
    """  const conversationId = parseMongoId(req.params.conversationId);
  const conversation = await Conversation.byId(conversationId);
  conversation.medical_team_read = true;""",
    """  const conversationId = parseMongoId(req.params.conversationId);
  const conversation = await Conversation.byId(conversationId);
  new EntityPossessionValidator(req.sessionUser).validate(conversation);
  conversation.medical_team_read = true;""",
)

patch(
    "controllers/conversationController.js",
    """exports.addMessageToConversation = async (req, res) => {
  const orgId = req.params.orgId;
  const conversationId = req.params.conversationId;
  const payload = req.body;
  const socket_id = req.body.socket_id;
  const message = await Message.create({
    organization: orgId,
    conversation_id: conversationId,
    blocks: payload.blocks,
    author: getAuthorPayload(req.sessionUser),
    attachments: payload.attachments,
    read: payload.read,
    internal_message: payload.internal_message,
  });

  const conversation = await Conversation.findById(message.conversation_id);""",
    """exports.addMessageToConversation = async (req, res) => {
  const orgId = req.params.orgId;
  const conversationId = req.params.conversationId;
  const payload = req.body;
  const socket_id = req.body.socket_id;
  const conversation = await Conversation.byId(conversationId);
  new EntityPossessionValidator(req.sessionUser).validate(conversation);
  const message = await Message.create({
    organization: orgId,
    conversation_id: conversationId,
    blocks: payload.blocks,
    author: getAuthorPayload(req.sessionUser),
    attachments: payload.attachments,
    read: payload.read,
    internal_message: false,
  });""",
)

patch(
    "controllers/conversationController.js",
    """  const org_id = req.params.orgId;
  const conversationId = req.body.conversation_id;
  const socketId = req.body.socketId;""",
    """  const org_id = req.params.orgId;
  const conversationId = req.params.conversationId || req.body.conversation_id;
  const conversation = await Conversation.byId(conversationId);
  new EntityPossessionValidator(req.sessionUser).validate(conversation);
  const socketId = req.body.socketId;""",
)

# 5. subscriptionController.js: get_subscription_medication -> EntityPossessionValidator on subscription & prescription
patch(
    "controllers/subscriptionController.js",
    """exports.get_subscription_medication = async (req, res) => {
  const { subscriptionId } = req.params;
  const { prescription_id } = req.query;

  const subscription = await Subscription.byId(subscriptionId);

  const prescription = await Prescription.byId(prescription_id);""",
    """exports.get_subscription_medication = async (req, res) => {
  const { subscriptionId } = req.params;
  const { prescription_id } = req.query;

  const subscription = await Subscription.byId(subscriptionId);
  new EntityPossessionValidator(req.sessionUser).validate(subscription);

  const prescription = await Prescription.byId(prescription_id);
  new EntityPossessionValidator(req.sessionUser).validate(prescription);""",
)

# 6. userController.js: resetPasswordToken -> check orgId, non-empty token, verify JWT, clear reset_token after use
patch(
    "controllers/userController.js",
    """exports.resetPasswordToken = async (req, res) => {
  const user = await User.byId(req.params.userId);
  if (req.body.reset_token !== user.reset_token) {
    throw USER.INVALID_RESET_TOKEN;
  }
  const newPassword = req.body.new_password;
  jwt.verify(user.reset_token, process.env.SECRET);
  await user.updatePassword(newPassword);
  res.json({ message: 'Password Saved' });
};""",
    """exports.resetPasswordToken = async (req, res) => {
  const user = await User.byId(req.params.userId);
  if (String(user.organization) !== String(req.params.orgId)) {
    throw USER.INVALID_RESET_TOKEN;
  }
  if (!req.body.reset_token || !user.reset_token || typeof req.body.reset_token !== 'string' || req.body.reset_token !== user.reset_token) {
    throw USER.INVALID_RESET_TOKEN;
  }
  const newPassword = req.body.new_password;
  jwt.verify(user.reset_token, process.env.SECRET);
  await user.updatePassword(newPassword);
  await User.updateOne({ _id: user._id }, { $unset: { reset_token: 1 } });
  res.json({ message: 'Password Saved' });
};""",
)

# 7. intakeController.js: assignIntake -> validate target physician belongs to orgId
patch(
    "controllers/intakeController.js",
    """const { INTAKES } = require('#zp/constants/errors');""",
    """const { INTAKES, UNAUTHORIZED_ENTITY_ACCESS } = require('#zp/constants/errors');""",
)
patch(
    "controllers/intakeController.js",
    """  const physician = await Physician.byId(physicianId);
  const intake = await new IntakeFind(req.sessionUser)""",
    """  const physician = await Physician.byId(physicianId);
  if (!physician.isPartOfOrganization(orgId)) {
    throw UNAUTHORIZED_ENTITY_ACCESS;
  }
  const intake = await new IntakeFind(req.sessionUser)""",
)

# 8. middleware/accessCheck.js: include patient_id (snake_case) in strict physician subject check
patch(
    "middleware/accessCheck.js",
    """if (options.strict && ('userId' in req.params || 'patientId' in req.params) && !await checkSubjectPhysician(req, id)) {""",
    """if (options.strict && ('userId' in req.params || 'patientId' in req.params || 'patient_id' in req.params) && !await checkSubjectPhysician(req, id)) {""",
)

print("Task 9 oracle patches applied cleanly.")
PY

/workspace/stack.sh restart
