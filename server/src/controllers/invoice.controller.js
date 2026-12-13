const { createInvoice, getInvoices, getInvoiceById } = require("../services/invoice.service");

const createInvoiceController = async (req, res) => {
  try {
    const userId = req.user.id;
    const { items } = req.body;
    const invoice = await createInvoice(userId, items);
    res.status(201).json({
      success: true,
      data: { invoice },
      message: "Invoice created successfully",
    });
  } catch (error) {
    res.status(400).json({ success: false, message: error.message });
  }
};

const getInvoicesController = async (req, res) => {
  try {
    const userId = req.user.id;
    const invoices = await getInvoices(userId);
    res.json({
      success: true,
      data: { invoices },
      message: "Invoices retrieved",
    });
  } catch (error) {
    res.status(500).json({ success: false, message: error.message });
  }
};

const getInvoiceController = async (req, res) => {
  try {
    const userId = req.user.id;
    const invoice = await getInvoiceById(userId, req.params.id);
    if (!invoice) {
      return res.status(404).json({ success: false, message: "Invoice not found" });
    }
    res.json({
      success: true,
      data: { invoice },
      message: "Invoice retrieved",
    });
  } catch (error) {
    res.status(500).json({ success: false, message: error.message });
  }
};

module.exports = { createInvoiceController, getInvoicesController, getInvoiceController };
