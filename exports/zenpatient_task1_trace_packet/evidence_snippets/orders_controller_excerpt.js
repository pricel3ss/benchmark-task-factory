// Final submitted file excerpt: zenpatient-api/controllers/v2/orders_controller.js (lines 58-76)
58: };
59: 
60: exports.fulfill_order = async (req, res) => {
61:   return res.json(await OrderService.fulfillOrder(req.zenpatient_organization, req.params.order_id));
62: };
63: 
64: exports.submit_order = async (req, res) => {
65:   return res.json(await OrderService.fulfillAndPayOrder(req.zenpatient_organization, req.params.order_id));
66: };
67: 
68: exports.cancelOrder = async (req, res) => {
69:   const order = await Order.findById(req.params.orderId)
70:     .populate(FULFILLMENT_VENDOR_POPULATE_OBJECT);
71: 
72:   new EntityPossessionValidator(req.sessionUser).validate(order);
73: 
74:   const command = new CancelOrder(order);
75:   await command.execute();
76:   // eslint-disable-next-line no-magic-numbers
