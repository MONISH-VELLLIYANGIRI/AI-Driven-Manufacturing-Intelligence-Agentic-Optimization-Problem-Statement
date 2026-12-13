const mongoose = require("mongoose");

const invoiceSchema = new mongoose.Schema({
  userId: { type: mongoose.Schema.Types.ObjectId, ref: "User", required: true },
  items: [{ name: String, quantity: Number, price: Number }],
  totalAmount: { type: Number },
  gstAmount: { type: Number },
  stockDeducted: { type: Boolean, default: false },
}, { timestamps: true });

module.exports = mongoose.model("Invoice", invoiceSchema);
