const Product = require("../models/Product");
const Invoice = require("../models/Invoice");

const GST_RATE = 0.18; // 18% GST

const calculateGST = (amount) => {
  const cgst = amount * (GST_RATE / 2);
  const sgst = amount * (GST_RATE / 2);
  return { cgst, sgst, totalGst: cgst + sgst };
};

const createInvoice = async (userId, items) => {
  // Validate stock availability for each product
  for (const item of items) {
    const product = await Product.findOne({ _id: item.productId, userId });
    if (!product) {
      throw new Error(`Product not found: ${item.productId}`);
    }
    if (product.quantity < item.quantity) {
      throw new Error(`Insufficient stock for product: ${product.name}`);
    }
  }

  // Calculate totals
  let subtotal = 0;
  for (const item of items) {
    subtotal += item.price * item.quantity;
  }

  const { totalGst } = calculateGST(subtotal);
  const totalAmount = subtotal + totalGst;

  // Deduct stock
  for (const item of items) {
    await Product.findOneAndUpdate(
      { _id: item.productId, userId },
      { $inc: { quantity: -item.quantity } }
    );
  }

  // Create invoice
  const invoice = await Invoice.create({
    userId,
    items,
    totalAmount,
    gstAmount: totalGst,
    stockDeducted: true,
  });

  return invoice;
};

const getInvoices = async (userId) => {
  return await Invoice.find({ userId }).sort({ createdAt: -1 });
};

const getInvoiceById = async (userId, invoiceId) => {
  return await Invoice.findOne({ _id: invoiceId, userId });
};

module.exports = { createInvoice, getInvoices, getInvoiceById, calculateGST };
