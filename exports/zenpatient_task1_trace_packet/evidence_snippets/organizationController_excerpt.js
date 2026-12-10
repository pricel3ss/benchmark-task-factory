// Final submitted file excerpt: zenpatient-api/controllers/organizationController.js (lines 38-52)
38: 
39: exports.create_organization = async (req, res) => {
40:   // todo: add authorization
41:   const payload = req.body;
42:   return res.json(await Organization.createNew(payload.name, payload.email));
43: };
44: 
45: exports.update_organization = async (req, res) => {
46:   // todo: add validation
47:   // todo: check if user can update organization
48:   // todo: restrict write access to some organization fields
49:   // todo: move to authorization v2
50:   res.json(await organizationFactory.updateOrganizationHandler(req.params.orgId, req.body));
51: };
52: 
