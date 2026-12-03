"""
Mini demo dataset: an online-shop system.
 - REQUIREMENTS : natural-language documentation (the "queries")
 - CODE         : Java-like source files (the "document collection")
 - ANSWER_SET   : the true (oracle) links, as in CoEST benchmarks

NOTE: The real CoEST data (EasyClinic / eTour) cannot be downloaded in this offline
sandbox. On your laptop you can swap this file for the real data with load_coest()
at the bottom (see README).
"""
import os

REQUIREMENTS = {
 "R01": "The customer can cancel an order before it is shipped.",
 "R02": "A new user can sign up by giving name, email and home address.",
 "R03": "The system accepts credit card payment and gives money back for cancelled orders.",
 "R04": "Customers can put products in a basket and change the quantity of each item.",
 "R05": "The system warns the administrator when the stock of a product is low.",
 "R06": "The shipping fee is computed from the delivery address and the parcel weight.",
 "R07": "Users must log in with a password and passwords are stored securely.",
 "R08": "Customers can search products by keyword, filter by category and sort by price.",
 "R09": "Customers can write a review and rate a product.",
 "R10": "The system sends confirmation emails and text messages to customers.",
 "R11": "A customer can apply a coupon to get a discount on the order.",
 "R12": "An invoice with tax is produced after payment is completed.",
 "R13": "Customers can save products for later in a wishlist.",
 "R14": "Managers can view the monthly sales revenue.",
 "R15": "Administrators can add, edit and remove products from the catalogue.",
 "R16": "The customer can send back a purchased item and ask for a refund.",
}

CODE = {
"OrderService.java": """
package shop.order;
public class OrderService {
    /** Places a new order for the customer */
    public Order placeOrder(Customer cust, Cart cart) { return new Order(cust, cart); }
    /** Cancel the order if status is not shipped */
    public boolean cancelOrder(int orderId) {
        Order ord = orderRepo.findById(orderId);
        if (ord.getOrderStatus() == Status.SHIPPED) return false;
        ord.setOrderStatus(Status.CANCELLED);
        paymentProcessor.refundPayment(ord);
        return true;
    }
    public Status getOrderStatus(int orderId) { return orderRepo.findById(orderId).getOrderStatus(); }
}""",
"CustomerRegistration.java": """
package shop.customer;
public class CustomerRegistration {
    /** Register a new customer account (sign up) */
    public Customer registerCustomer(String custName, String email, String custAddr) {
        if (!validateEmail(email)) throw new IllegalArgumentException("bad email");
        return customerRepo.save(new Customer(custName, email, custAddr));
    }
    private boolean validateEmail(String email) { return email.contains("@"); }
}""",
"PaymentProcessor.java": """
package shop.payment;
public class PaymentProcessor {
    /** Process the payment of an order using a credit card */
    public Receipt processPayment(Order ord, CreditCard cc) { return chargeCard(cc, ord.getTotalAmt()); }
    private Receipt chargeCard(CreditCard cc, double amt) { return gateway.charge(cc, amt); }
    /** Refund the money to the card when an order is cancelled */
    public void refundPayment(Order ord) { gateway.refund(ord.getPaymentId()); }
}""",
"CartManager.java": """
package shop.cart;
public class CartManager {
    /** Add an item to the shopping cart */
    public void addItemToCart(Cart cart, Product prod, int itemQty) { cart.add(prod, itemQty); }
    public void removeItem(Cart cart, Product prod) { cart.remove(prod); }
    /** Change the qty of an item in the cart */
    public void updateItemQty(Cart cart, Product prod, int newQty) { cart.setQty(prod, newQty); }
    public double calcCartTotal(Cart cart) { return cart.sumPrices(); }
}""",
"InventoryChecker.java": """
package shop.inventory;
public class InventoryChecker {
    /** Check the stock level of a product */
    public int checkStock(Product prod) { return stockRepo.getQty(prod.getId()); }
    public void updateQty(Product prod, int delta) { stockRepo.addQty(prod.getId(), delta); }
    /** Alert the admin if the stock is below the minimum */
    public void lowStockAlert(Product prod) {
        if (checkStock(prod) < MIN_STOCK) notificationSender.notifyAdmin(prod);
    }
}""",
"ShippingCalculator.java": """
package shop.shipping;
public class ShippingCalculator {
    /** Calculate shipping cost from the delivery address and weight */
    public double calcShipCost(Address deliveryAddr, double parcelWeight) {
        return BASE_RATE + zoneRate(deliveryAddr) * parcelWeight;
    }
    public Date estimateDelivery(Address deliveryAddr) { return Date.today().plusDays(zoneDays(deliveryAddr)); }
}""",
"LoginController.java": """
package shop.security;
public class LoginController {
    /** Log in a user by checking the password hash */
    public boolean authenticateUser(String username, String pwd) {
        return userRepo.getPwdHash(username).equals(hashPwd(pwd));
    }
    /** Passwords are never stored in plain text */
    private String hashPwd(String pwd) { return Sha256.digest(pwd); }
    public void logoutUser(Session sess) { sess.invalidate(); }
}""",
"ProductSearch.java": """
package shop.catalog;
public class ProductSearch {
    /** Search the products by keyword */
    public List<Product> searchProducts(String keyword) { return catalogRepo.findByKeyword(keyword); }
    public List<Product> filterByCategory(List<Product> prods, String category) { return prods.filter(category); }
    public List<Product> sortByPrice(List<Product> prods) { return prods.sortBy(Product::getPrice); }
}""",
"ReviewManager.java": """
package shop.review;
public class ReviewManager {
    /** A customer writes a review for a product */
    public Review addReview(Customer cust, Product prod, String reviewText) { return reviewRepo.save(new Review(cust, prod, reviewText)); }
    /** Rate the product from one to five stars */
    public void rateProduct(Customer cust, Product prod, int stars) { ratingRepo.save(cust, prod, stars); }
    public void deleteReview(int reviewId) { reviewRepo.delete(reviewId); }
}""",
"NotificationSender.java": """
package shop.notify;
public class NotificationSender {
    /** Send a confirmation email message to the customer */
    public void sendEmailMsg(Customer cust, String msg) { mailer.send(cust.getEmail(), msg); }
    /** Send an SMS text message to the customer phone */
    public void sendSmsMsg(Customer cust, String msg) { smsGateway.send(cust.getPhone(), msg); }
    public void notifyAdmin(Product prod) { sendEmailMsg(adminUser, "Stock low: " + prod.getName()); }
}""",
"DiscountEngine.java": """
package shop.discount;
public class DiscountEngine {
    /** Apply a coupon code to an order */
    public Order applyCoupon(Order ord, String couponCode) {
        if (!validateCouponCode(couponCode)) return ord;
        ord.setTotal(ord.getTotal() - calcDiscount(ord, couponCode));
        return ord;
    }
    public double calcDiscount(Order ord, String couponCode) { return couponRepo.percent(couponCode) * ord.getTotal(); }
    private boolean validateCouponCode(String couponCode) { return couponRepo.exists(couponCode); }
}""",
"InvoiceGenerator.java": """
package shop.invoice;
public class InvoiceGenerator {
    /** Generate the invoice after the payment, including the tax */
    public Invoice generateInvoice(Order ord, Receipt rcpt) { return new Invoice(ord, calcTax(ord), rcpt); }
    public double calcTax(Order ord) { return ord.getTotal() * TAX_RATE; }
    public void printReceipt(Invoice inv) { printer.print(inv); }
}""",
"WishlistManager.java": """
package shop.wishlist;
public class WishlistManager {
    /** Save a product in the wish list for later */
    public void addToWishlist(Customer cust, Product prod) { wishRepo.add(cust.getId(), prod.getId()); }
    public void removeFromWishlist(Customer cust, Product prod) { wishRepo.remove(cust.getId(), prod.getId()); }
}""",
"ReportGenerator.java": """
package shop.report;
public class ReportGenerator {
    /** Sales report for managers */
    public Report salesReport(Date from, Date to) { return new Report(orderRepo.between(from, to)); }
    /** Total revenue of a given month */
    public double monthlyRevenue(int year, int month) { return orderRepo.sumTotals(year, month); }
}""",
"AdminPanel.java": """
package shop.admin;
public class AdminPanel {
    /** Administrator adds a new product to the catalog */
    public void addProduct(Product prod) { catalogRepo.insert(prod); }
    public void editProduct(Product prod) { catalogRepo.update(prod); }
    public void deleteProduct(int prodId) { catalogRepo.delete(prodId); }
}""",
"ReturnHandler.java": """
package shop.returns;
public class ReturnHandler {
    /** Customer asks to return a purchased item */
    public ReturnRequest requestReturn(Customer cust, OrderItem item) { return returnRepo.save(new ReturnRequest(cust, item)); }
    /** Approve the return and refund the customer */
    public void approveReturn(ReturnRequest req) { paymentProcessor.refundPayment(req.getOrder()); }
}""",
}

ANSWER_SET = {
 "R01": ["OrderService.java"],
 "R02": ["CustomerRegistration.java"],
 "R03": ["PaymentProcessor.java", "OrderService.java"],
 "R04": ["CartManager.java"],
 "R05": ["InventoryChecker.java", "NotificationSender.java"],
 "R06": ["ShippingCalculator.java"],
 "R07": ["LoginController.java"],
 "R08": ["ProductSearch.java"],
 "R09": ["ReviewManager.java"],
 "R10": ["NotificationSender.java"],
 "R11": ["DiscountEngine.java"],
 "R12": ["InvoiceGenerator.java", "PaymentProcessor.java"],
 "R13": ["WishlistManager.java"],
 "R14": ["ReportGenerator.java"],
 "R15": ["AdminPanel.java"],
 "R16": ["ReturnHandler.java", "PaymentProcessor.java"],
}

def load_coest(req_dir, code_dir, answer_file):
    """Load real data. req_dir/code_dir = folders of text files; answer_file lines: 'REQ_ID CODE_FILE'."""
    reqs = {os.path.splitext(f)[0]: open(os.path.join(req_dir, f), errors="ignore").read()
            for f in sorted(os.listdir(req_dir))}
    code = {f: open(os.path.join(code_dir, f), errors="ignore").read()
            for f in sorted(os.listdir(code_dir))}
    ans = {}
    for line in open(answer_file):
        p = line.split()
        if len(p) >= 2:
            ans.setdefault(p[0], []).append(p[1])
    return reqs, code, ans
