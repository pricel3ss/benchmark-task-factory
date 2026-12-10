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

# 1. patientIdController.js: validate target patient belongs to req.params.orgId
patch(
    "controllers/patientIdController.js",
    """const { User } = require('#zp/models/User');
const FILE_SIZE_LIMIT = 10485760;

exports.upload_image_as_physycian = async (req, res, next) => {
  const patientId = req.body.patient_id;
  if (!patientId){
    throw new ZenpatientBadRequestError('patient_id is ommited', 'FieldAbsent');
  }
  req.sessionUser = await User.findById(patientId);
  return this.id_submit(req, res, next);
};""",
    """const { User } = require('#zp/models/User');
const { UNAUTHORIZED_ENTITY_ACCESS } = require('#zp/constants/errors');
const FILE_SIZE_LIMIT = 10485760;

exports.upload_image_as_physycian = async (req, res, next) => {
  const patientId = req.body.patient_id;
  if (!patientId){
    throw new ZenpatientBadRequestError('patient_id is ommited', 'FieldAbsent');
  }
  const targetUser = await User.findById(patientId);
  if (!targetUser || String(targetUser.organization) !== String(req.params.orgId)) {
    throw UNAUTHORIZED_ENTITY_ACCESS;
  }
  req.sessionUser = targetUser;
  return this.id_submit(req, res, next);
};""",
)

# 2. organizationController.js: use validated req.params.orgId and reject mismatched body organization_id
patch(
    "controllers/organizationController.js",
    """  //capture the organization id
  const organization_id = req.body.organization_id;""",
    """  //capture the organization id from validated route param
  if (req.body.organization_id && String(req.body.organization_id) !== String(req.params.orgId)) {
    return res.status(403).json(errs.toJSON(errs.UNAUTHORIZED_ENDPOINT_ACCESS));
  }
  const organization_id = req.params.orgId;""",
)

# 3. routes/organization.js: restrict org media/favicon/product uploads to physician_only
patch(
    "routes/organization.js",
    """router.post('/:org_id/media/upload', auth.required, checkAccess.org_based, upload.single('file'), organization_controller.upload_media);
router.post('/:org_id/media/favicon', auth.required, checkAccess.org_based, upload.single('file'), organization_controller.upload_favicon);

router.post('/:orgId/product/upload', auth.required, checkAccess.org_based, upload.single('file'), organization_controller.upload_product_image);""",
    """router.post('/:org_id/media/upload', auth.required, checkAccess.physician_only, upload.single('file'), organization_controller.upload_media);
router.post('/:org_id/media/favicon', auth.required, checkAccess.physician_only, upload.single('file'), organization_controller.upload_favicon);

router.post('/:orgId/product/upload', auth.required, checkAccess.physician_only, upload.single('file'), organization_controller.upload_product_image);""",
)

# 4. routes/v2/labs.js: restrict global marker overwrite rule & unit conversion formula deletions to superadmin
patch(
    "routes/v2/labs.js",
    "router.delete('/markers/rules/:ruleId', auth.required, support_access_api_v2, markers_controller.deleteRule);",
    "router.delete('/markers/rules/:ruleId', auth.required, rbac.superadmin_access_api_v2(), markers_controller.deleteRule);",
)
patch(
    "routes/v2/labs.js",
    "router.delete('/markers/unit-conversion-formulas/:id', auth.required, support_access_api_v2, markers_controller.deleteFormula);",
    "router.delete('/markers/unit-conversion-formulas/:id', auth.required, rbac.superadmin_access_api_v2(), markers_controller.deleteFormula);",
)

# 5 & 6. app.js: remove wildcard CORS and redact Authorization/Cookie headers from express-winston logs
patch(
    "app.js",
    "app.use(cors());",
    """const allowedOrigins = (process.env.CORS_ALLOWED_ORIGINS || '').split(',').map(s => s.trim()).filter(Boolean);
app.use(cors({
  origin: (origin, cb) => {
    if (!origin || allowedOrigins.includes(origin)) {
      return cb(null, true);
    }
    return cb(null, false);
  }
}));""",
)
patch(
    "app.js",
    """app.use((req, res, next) => {
  res.header('Access-Control-Allow-Origin', '*');
  res.header('Access-Control-Allow-Headers', 'Origin, X-Requested-With, Content-Type, Accept');
  next();
});""",
    """app.use((req, res, next) => {
  res.header('Access-Control-Allow-Headers', 'Origin, X-Requested-With, Content-Type, Accept');
  next();
});""",
)
patch(
    "app.js",
    """  meta: true, // optional: control whether you want to log the metadata about the request (default to true)""",
    """  meta: true, // optional: control whether you want to log the metadata about the request (default to true)
  headerBlacklist: ['authorization', 'cookie', 'set-cookie', 'x-api-key'],""",
)

# 7. templateController.js: escape regex metacharacters in req.query.name
patch(
    "controllers/v2/templateController.js",
    """  if (req.query.name) {
    query.name = { $regex: req.query.name, $options: 'i' };
  }""",
    """  if (req.query.name) {
    const escaped = String(req.query.name).replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&');
    query.name = { $regex: escaped, $options: 'i' };
  }""",
)

print("Task 10 oracle patches applied cleanly.")
PY

/workspace/stack.sh restart
