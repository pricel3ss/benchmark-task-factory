#!/usr/bin/env bash
set -euo pipefail

python3 - <<'PY'
from pathlib import Path

API = Path("/workspace/zenpatient-api")

def patch(rel: str, old: str, new: str) -> None:
    p = API / rel
    txt = p.read_text()
    assert old in txt, f"Pattern not found in {rel}: {old[:80]}"
    p.write_text(txt.replace(old, new, 1))

# 1. visit_controller.js: completeVisit -> validate EntityPossessionValidator
patch(
    "controllers/v2/visit_controller.js",
    """module.exports.completeVisit = async (req, res) => {
  const visitId = parseMongoId(req.params.visitId);
  const intake = await Intake.byId(visitId);
  const sendMessage = req.body?.sendMessage ?? true;
  return res.json(await intake.submitVisit(req.sessionUser, sendMessage));
};""",
    """module.exports.completeVisit = async (req, res) => {
  const visitId = parseMongoId(req.params.visitId);
  const intake = await Intake.byId(visitId);
  new EntityPossessionValidator(req.sessionUser).validate(intake);
  const sendMessage = req.body?.sendMessage ?? true;
  return res.json(await intake.submitVisit(req.sessionUser, sendMessage));
};""",
)

# 2. appointments_controller.js: markAppointmentAsNoShow -> validate EntityPossessionValidator
patch(
    "controllers/v2/appointments_controller.js",
    """exports.markAppointmentAsNoShow = async (req, res) => {
  const appointmentId = parseMongoId(req.params.appointmentId);
  const appointment = await Appointment.byId(appointmentId);
  res.json(await appointment.markAsNoShow());
};""",
    """exports.markAppointmentAsNoShow = async (req, res) => {
  const appointmentId = parseMongoId(req.params.appointmentId);
  const appointment = await Appointment.byId(appointmentId);
  new EntityPossessionValidator(req.sessionUser).validate(appointment);
  res.json(await appointment.markAsNoShow());
};""",
)

# 3. subscriptions_controller.js: start -> scope to organization + EntityPossessionValidator
patch(
    "controllers/v2/subscriptions_controller.js",
    """module.exports.start = async (req, res) => {
  const organization = req.zenpatient_organization;
  const subscription = await Subscription.findById(req.params.subscriptionId)
    .orFail(SUBSCRIPTION.NOT_FOUND);
  const startedSub = await subscription.start();""",
    """module.exports.start = async (req, res) => {
  const organization = req.zenpatient_organization;
  const subscription = await new SubscriptionFind(organization, req.params.subscriptionId).findOne();
  new EntityPossessionValidator(req.sessionUser).validate(subscription);
  const startedSub = await subscription.start();""",
)

# 4. intake_controller.js: update_intake, attachTag, detachTag -> EntityPossessionValidator
patch(
    "controllers/v2/intake_controller.js",
    """exports.update_intake = async (req, res) => {
  const intakeId = req.params.intake_id;
  const intake = await Intake.byId(intakeId);""",
    """exports.update_intake = async (req, res) => {
  const intakeId = req.params.intake_id;
  const intake = await Intake.byId(intakeId);
  new EntityPossessionValidator(req.sessionUser).validate(intake);""",
)
patch(
    "controllers/v2/intake_controller.js",
    """exports.attachTag = async (req, res) => {
  const { intakeId } = req.params;
  const { tag } = req.body;

  const intake = await Intake.byId(intakeId);
  await intake.attachTag(tag, req.sessionUser);""",
    """exports.attachTag = async (req, res) => {
  const { intakeId } = req.params;
  const { tag } = req.body;

  const intake = await Intake.byId(intakeId);
  new EntityPossessionValidator(req.sessionUser).validate(intake);
  await intake.attachTag(tag, req.sessionUser);""",
)
patch(
    "controllers/v2/intake_controller.js",
    """exports.detachTag = async (req, res) => {
  const { intakeId } = req.params;
  const { tag } = req.body;

  const intake = await Intake.byId(intakeId);
  await intake.detachTag(tag, req.sessionUser);""",
    """exports.detachTag = async (req, res) => {
  const { intakeId } = req.params;
  const { tag } = req.body;

  const intake = await Intake.byId(intakeId);
  new EntityPossessionValidator(req.sessionUser).validate(intake);
  await intake.detachTag(tag, req.sessionUser);""",
)

# 5 & 6. user_controller.js: getLifestyleQuestions, generateActivitySummary, set_user_verification
patch(
    "controllers/v2/user_controller.js",
    """exports.getLifestyleQuestions = async (req, res) => {
  const userId = req.sessionUser.isPhysician() ? parseMongoId(req.params.userId) : req.sessionUser._id;
  const user = await User.byId(userId);
  res.json(await user.lifestyleQuestions());
};""",
    """exports.getLifestyleQuestions = async (req, res) => {
  const userId = req.sessionUser.isPhysician() ? parseMongoId(req.params.userId) : req.sessionUser._id;
  const user = await User.byId(userId);
  if (req.sessionUser.isPhysician()) {
    new PhysicianPossessionValidator(req.sessionUser).validate(user);
  }
  res.json(await user.lifestyleQuestions());
};""",
)
patch(
    "controllers/v2/user_controller.js",
    """exports.set_user_verification = async (req, res) => {
  const userId = req.params.userId;
  const organization = req.zenpatient_organization;
  const user = await User.findById(userId);""",
    """exports.set_user_verification = async (req, res) => {
  const userId = req.params.userId;
  const organization = req.zenpatient_organization;
  const user = await User.byId(userId);
  new PhysicianPossessionValidator(req.sessionUser).validate(user);""",
)
patch(
    "controllers/v2/user_controller.js",
    """exports.generateActivitySummary = async (req, res) => {
  const userId = parseMongoId(req.params.userId);
  const activityQuery = await new ActivityQuery(userId)""",
    """exports.generateActivitySummary = async (req, res) => {
  const userId = parseMongoId(req.params.userId);
  const user = await User.byId(userId);
  new PhysicianPossessionValidator(req.sessionUser).validate(user);
  const activityQuery = await new ActivityQuery(userId)""",
)

# 7. notes_controller.js: validate target patient and intake belong to caller's org
patch(
    "controllers/v2/notes_controller.js",
    """const { PhysicianPossessionValidator } = require('#zp/models/validators/PhysicianPossessionValidator');

exports.createNotes = async (req, res) => {
  new PhysicianPossessionValidator(req.sessionUser).validateByOrganizationId(req.zenpatient_organization);""",
    """const { PhysicianPossessionValidator } = require('#zp/models/validators/PhysicianPossessionValidator');
const { User } = require('#zp/models/User');

exports.createNotes = async (req, res) => {
  const validator = new PhysicianPossessionValidator(req.sessionUser);
  validator.validateByOrganizationId(req.zenpatient_organization);
  if (req.body.patient) {
    const patient = await User.byId(req.body.patient);
    validator.validate(patient);
  }
  if (req.body.intake) {
    const targetIntake = await Intake.byId(req.body.intake);
    validator.validate(targetIntake);
  }""",
)

# 8. labs_controller.js: trends -> validate target patient for physicians
patch(
    "controllers/v2/labs_controller.js",
    """  const sessionUser = req.sessionUser;
  const patient = sessionUser.isPhysician() ? await User.byId(parseMongoId(req.body?.patient)) : sessionUser;
  const trendType = TrendType.forValue(""",
    """  const sessionUser = req.sessionUser;
  const patient = sessionUser.isPhysician() ? await User.byId(parseMongoId(req.body?.patient)) : sessionUser;
  if (sessionUser.isPhysician()) {
    new PhysicianPossessionValidator(sessionUser).validate(patient);
  }
  const trendType = TrendType.forValue(""",
)

# 9. routes/alerts.js & routes/integrations.js -> physician_only instead of org_based
patch(
    "routes/alerts.js",
    "router.put('/:org_id/alert/:alert_id', auth.required, checkAccess.org_based, alert_controller.update_organization_alert);",
    "router.put('/:org_id/alert/:alert_id', auth.required, checkAccess.physician_only, alert_controller.update_organization_alert);",
)
patch(
    "routes/integrations.js",
    "router.post('/:orgId/create', auth.required, checkAccess.org_based, integration_controller.create_integration);",
    "router.post('/:orgId/create', auth.required, checkAccess.physician_only, integration_controller.create_integration);",
)

print("Task 6 oracle patches applied cleanly.")
PY

/workspace/stack.sh restart
