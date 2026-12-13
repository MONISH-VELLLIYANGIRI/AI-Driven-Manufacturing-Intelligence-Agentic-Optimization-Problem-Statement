const express = require("express");
const router = express.Router();
const { createInvoiceController, getInvoicesController, getInvoiceController } = require("../controllers/invoice.controller");
const { protect } = require("../middleware/auth.middleware");

router.post("/invoices", protect, createInvoiceController);
router.get("/invoices", protect, getInvoicesController);
router.get("/invoices/:id", protect, getInvoiceController);

module.exports = router;