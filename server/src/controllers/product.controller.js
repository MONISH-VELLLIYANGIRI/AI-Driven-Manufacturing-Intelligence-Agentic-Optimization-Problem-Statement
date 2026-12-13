const Product = require("../models/Product");
const { createInvoice } = require("../services/invoice.service");

const getProducts = async (req, res) => {
  try {
    const userId = req.user.id;
    const products = await Product.find({ userId });
    res.json({
      success: true,
      data: { products },
      message: "Products retrieved for user",
    });
  } catch (error) {
    res.status(500).json({ success: false, message: error.message });
  }
};

module.exports = { getProducts };
