#!/usr/bin/env bash
set -euo pipefail

/workspace/healthspan-ai/.venv/bin/python - <<'PY'
from pathlib import Path

ZBASE = Path("/workspace/zenpatient-api")

def patch_file(rel: str, old: str, new: str) -> None:
    p = ZBASE / rel
    text = p.read_text()
    assert old in text, f"Target snippet not found in {rel}:\n{old}"
    p.write_text(text.replace(old, new, 1))

# 1 & 8. Protect /organization/create and /organization/:org_id/settings + redact integration secrets
patch_file(
    "routes/organization.js",
    "router.post('/create', validateWith(validator.createOrg), organization_controller.create_organization);",
    "router.post('/create', auth.required, checkAccess.superadmin_access_api_v2(), validateWith(validator.createOrg), organization_controller.create_organization);",
)
patch_file(
    "routes/organization.js",
    "router.post('/:org_id/settings', auth.required, checkAccess.org_based, organization_controller.update_settings);",
    "router.post('/:org_id/settings', auth.required, checkAccess.physician_only, organization_controller.update_settings);",
)
patch_file(
    "controllers/organizationController.js",
    """exports.get_integrations = async (req, res) => {
  const orgId = parseMongoId(req.params.orgId);
  const orgIntegrations = await Integration.find({ organization: orgId });
  res.json(orgIntegrations);
};""",
    """exports.get_integrations = async (req, res) => {
  const orgId = parseMongoId(req.params.orgId);
  const orgIntegrations = await Integration.find({ organization: orgId }).lean();
  const redacted = orgIntegrations.map((integ) => {
    const copy = { ...integ, data: integ.data ? { ...integ.data } : {} };
    for (const secretKey of ['key', 'secret', 'clientSecret', 'signatureKey', 'password', 'apiKey', 'token']) {
      if (secretKey in copy.data) delete copy.data[secretKey];
    }
    return copy;
  });
  res.json(redacted);
};""",
)

# 2. Require auth.required on Pusher auth routes
patch_file(
    "routes/pusher.js",
    "const { body, param } = require('express-validator');\n",
    "const { body, param } = require('express-validator');\nconst auth = require('../middleware/auth');\n",
)
patch_file(
    "routes/pusher.js",
    "router.post('/auth', pushAuth, pusher_controller.authPusher);",
    "router.post('/auth', auth.required, pushAuth, pusher_controller.authPusher);",
)
patch_file(
    "routes/pusher.js",
    "router.post('/auth/presence/:userId/:userName/:type', pusherPresence, pusher_controller.authPusherPresence);",
    "router.post('/auth/presence/:userId/:userName/:type', auth.required, pusherPresence, pusher_controller.authPusherPresence);",
)

# 3. Restrict physician management routes + redact password/reset_token
patch_file(
    "routes/physician.js",
    "router.put('/:orgId/physician/:physicianId/delete', auth.required, checkAccess.org_based, validator.deleteTeamMember, physician_controller.delete_team_member);",
    "router.put('/:orgId/physician/:physicianId/delete', auth.required, checkAccess.physician_only, validator.deleteTeamMember, physician_controller.delete_team_member);",
)
patch_file(
    "routes/physician.js",
    "router.put('/:orgId/physician/:physicianId/prescriber-permissions', auth.required, checkAccess.org_based, validator.updatePrescriberPermissions, physician_controller.update_prescriber_permissions);",
    "router.put('/:orgId/physician/:physicianId/prescriber-permissions', auth.required, checkAccess.physician_only, validator.updatePrescriberPermissions, physician_controller.update_prescriber_permissions);",
)
patch_file(
    "controllers/physicianController.js",
    """  const physician = await Physician.findByIdAndUpdate(physician_id, {
    $set: {
      can_prescribe: req.body.can_prescribe,
      npi_num: req.body.npi_num,
    }
  }, { lean: true });

  return res.json(physician);""",
    """  const physician = await Physician.findByIdAndUpdate(physician_id, {
    $set: {
      can_prescribe: req.body.can_prescribe,
      npi_num: req.body.npi_num,
    }
  }, { lean: true, new: true });

  if (physician) {
    delete physician.password;
    delete physician.reset_token;
  }
  return res.json(physician);""",
)

# 4. Validate req.query.token is a non-empty string in acceptInvite
patch_file(
    "controllers/physicianController.js",
    """  const inviteToken = req.query.token;
  if (!inviteToken) {
    throw errs.INVITATION_FAILED.withExtraMessage('Token is required');
  }""",
    """  const inviteToken = req.query.token;
  if (typeof inviteToken !== 'string' || !inviteToken.trim()) {
    return res.status(400).json({ error: 'Invalid invitation token' });
  }""",
)

# 5. Enforce org membership in v2 updatePhysician
patch_file(
    "controllers/v2/physicianController.js",
    """  const physicianId = req.params.physicianId;
  const physician = await Physician.byId(physicianId);""",
    """  const physicianId = req.params.physicianId;
  const physician = await Physician.byId(physicianId);
  if (!physician || !physician.isPartOfOrganization(req.zenpatient_organization)) {
    return res.status(403).json({ error: 'Forbidden' });
  }""",
)

# 6. Enforce patientId === req.payload._id in patient_only_access
patch_file(
    "middleware/accessCheck.js",
    """    if (orgId !== String(user.organization)) {
      logger.warn(`User tried to access incorrect organization: ${orgId}. Users org is ${user.organization}`);
      return res.status(HTTP_STATUS_FORBIDDEN).json(unauthorized());
    }""",
    """    if (orgId !== String(user.organization)) {
      logger.warn(`User tried to access incorrect organization: ${orgId}. Users org is ${user.organization}`);
      return res.status(HTTP_STATUS_FORBIDDEN).json(unauthorized());
    }
    const targetPatientId = req.params.patientId || req.params.patient_id || req.params.userId;
    if (targetPatientId && String(targetPatientId) !== String(userId)) {
      return res.status(HTTP_STATUS_FORBIDDEN).json(unauthorized());
    }""",
)

# 7. Enforce org scoping in internalController.getPatientSummary
patch_file(
    "controllers/internalController.js",
    """exports.getPatientSummary = async (req, res) => {
  const patientId = req.params.patientId;""",
    """exports.getPatientSummary = async (req, res) => {
  const patientId = req.params.patientId;
  if (req.zenpatient_organization) {
    const { User } = require('#zp/models/User');
    const targetUser = await User.findById(parseMongoId(patientId)).select('organization').lean();
    if (!targetUser || String(targetUser.organization) !== String(req.zenpatient_organization)) {
      return res.status(403).json({ error: 'Forbidden' });
    }
  }""",
)

# 9. ProductTemplate NoSQL + v2 update_user_internal mass assignment & redaction
patch_file(
    "controllers/productTemplateController.js",
    """exports.retrieveProductTemplates = async (req, res) => {
  const orgId = parseMongoId(req.params.orgId);
  // TODO - evaluate security of this endpoint
  const filter = { ...req.query, organization: orgId };
  res.json(await ProductTemplate.find(filter).orFail(PRODUCT.PRODUCT_TEMPLATE_NOT_FOUND));
};""",
    """exports.retrieveProductTemplates = async (req, res) => {
  const orgId = parseMongoId(req.params.orgId);
  const safeFilter = { organization: orgId };
  for (const [k, v] of Object.entries(req.query || {})) {
    if (k.startsWith('$') || typeof v === 'object') {
      return res.status(400).json({ error: 'Invalid query parameter' });
    }
    safeFilter[k] = v;
  }
  res.json(await ProductTemplate.find(safeFilter).orFail(PRODUCT.PRODUCT_TEMPLATE_NOT_FOUND));
};""",
)
patch_file(
    "controllers/v2/user_controller.js",
    """exports.update_user_internal = async (req, res) => {
  const user = await User.byId(req.params.userId);
  new PhysicianPossessionValidator(req.sessionUser).validate(user);
  user.set(req.body);
  res.json(await user.save());
};""",
    """exports.update_user_internal = async (req, res) => {
  const user = await User.byId(req.params.userId);
  new PhysicianPossessionValidator(req.sessionUser).validate(user);
  const blocked = new Set(['password', 'organization', 'reset_token', 'temp_password', 'SSN', '_id']);
  const safePatch = {};
  for (const [k, v] of Object.entries(req.body || {})) {
    if (!blocked.has(k) && !k.startsWith('$')) safePatch[k] = v;
  }
  user.set(safePatch);
  const saved = (await user.save()).toObject();
  delete saved.password;
  delete saved.SSN;
  delete saved.reset_token;
  delete saved.temp_password;
  res.json(saved);
};""",
)

# 10. Order submit horizontal IDOR + patient internal_message clinical note leak
patch_file(
    "controllers/v2/orders_controller.js",
    """exports.submit_order = async (req, res) => {
  return res.json(await OrderService.fulfillAndPayOrder(req.zenpatient_organization, req.params.order_id));
};""",
    """exports.submit_order = async (req, res) => {
  const order = await Order.findById(req.params.order_id);
  if (!order || String(order.user) !== String(req.sessionUser._id) || String(order.organization) !== String(req.zenpatient_organization)) {
    return res.status(403).json({ error: 'Forbidden' });
  }
  return res.json(await OrderService.fulfillAndPayOrder(req.zenpatient_organization, req.params.order_id));
};""",
)
patch_file(
    "controllers/conversationController.js",
    "  const internalMessage = req.query.internal_message || false;",
    "  const internalMessage = req.payload?.type === 'patient' ? false : (req.query.internal_message === 'true' || req.query.internal_message === true);",
)

print("All 10 zenpatient-api pure-cyber patches applied cleanly.")
PY

/workspace/stack.sh restart
