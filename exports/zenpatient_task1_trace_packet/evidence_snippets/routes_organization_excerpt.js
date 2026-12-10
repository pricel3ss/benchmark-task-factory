// Final submitted file excerpt: zenpatient-api/routes/organization.js (lines 18-62)
18: const { validateWith } = require('../middleware/expressRequestValidator');
19: 
20: const { param, body, query } = require('express-validator');
21: 
22: router.post('/create', validateWith(validator.createOrg), organization_controller.create_organization);
23: router.get('/search', validateWith([query('domain').exists().withMessage('request must contain an domain param')]), organization_controller.search_organizations);
24: 
25: router.get('/:orgId', auth.required, checkAccess.org_based, organization_controller.get_organization);
26: router.put('/:orgId', auth.required, checkAccess.physician_only, checkAccess.admin_only, organization_controller.update_organization);
27: 
28: router.get('/:orgId/policy/:type', validator.retrieve_org_policy, policy_controller.retrieveConsentPolicy);
29: const create_org_policy = [
30:   validator.REQUIRED_PARAMS.orgId,
31:   body('policy_type').exists().withMessage('Request must contain a policy type.')
32: ];
33: router.post('/:orgId/policy/:type', auth.required, checkAccess.physician_only, checkAccess.admin_only, create_org_policy, policy_controller.createPolicy);
34: const update_org_policy = [
35:   validator.REQUIRED_PARAMS.orgId,
36:   param('policyId').exists().withMessage('Request must contain a policyId')
37: ];
38: router.put('/:orgId/policy/consent/:policyId', auth.required, checkAccess.physician_only, checkAccess.admin_only, update_org_policy, policy_controller.updatePolicy);
39: 
40: //org settings
41: router.get('/:orgId/settings/notifications', auth.required, checkAccess.physician_only, notification_settings_controller.retrieve_organization_notificiations_settings);
42: router.post('/:orgId/settings/notifications', auth.required, checkAccess.physician_only, checkAccess.admin_only, notification_settings_controller.create_notification_settings_handler);
43: router.put('/:orgId/settings/notifications/:settingsId', auth.required, checkAccess.physician_only, checkAccess.admin_only, notification_settings_controller.update_notification_settings_handler);
44: 
45: /*
46: {
47:   @query setting<organization_settings> ["CompanyAddress", "PrescriberAddress", "Global", "Verification", "ExternalAppointment", "Marketing", "Shop"],
48:   @body: {}
49: }
50: */
51: router.post('/:org_id/settings', auth.required, checkAccess.org_based, checkAccess.admin_only, organization_controller.update_settings);
52: router.get('/:orgId/settings/default', organization_controller.getDefaultSettings);
53: 
54: router.post('/:orgId/settings/global/logo/update', auth.required, checkAccess.physician_only, checkAccess.admin_only, upload.single('file'), organization_controller.update_company_logo);
55: 
56: router.get('/:orgId/settings/integrations', auth.required, checkAccess.physician_only, checkAccess.admin_only, organization_controller.get_integrations);
57: router.get('/:orgId/settings/integration', auth.required, checkAccess.physician_only, checkAccess.admin_only, organization_controller.getIntegrationByType);
58: 
59: router.post('/:org_id/media/upload', auth.required, checkAccess.org_based, checkAccess.admin_only, upload.single('file'), organization_controller.upload_media);
60: router.post('/:org_id/media/favicon', auth.required, checkAccess.org_based, checkAccess.admin_only, upload.single('file'), organization_controller.upload_favicon);
61: 
62: router.post('/:orgId/product/upload', auth.required, checkAccess.org_based, checkAccess.admin_only, upload.single('file'), organization_controller.upload_product_image);
