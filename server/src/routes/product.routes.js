const express = require("express");
const router = express.Router();
const { getProducts } = require("../controllers/product.controller");
const { protect } = require("../middleware/auth.middleware");

router.get("/products", protect, getProducts);

module.exports = router;
