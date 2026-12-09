---
id: RF-shop
source: inbox/ayse-2026-12-08.md#L1
author: ayse
status: closed
---
## Request
I want to build an e-commerce site.

## N0 · Need
question: What goes wrong today, for whom, and how will you know that it works?
answer: "We sell at weekend markets only. People who want to order from home cannot, and we lose those sales. It works when a user finds a product and pays for it online without calling us."
source: user
by: ayse
children: [N1]

## N1 · Release scope
parent: N0
question: Which parts of the shop belong in the first release?
options: [browse products, pay by card at checkout, technology choices, order history, product reviews]
recommended: [browse products, pay by card at checkout, technology choices]
answer: browse products, pay by card at checkout, technology choices
source: suggestion
by: ayse
children: [N2, N3, N4, N13]
out_of_scope: [order history, product reviews]

## N2 · Browsing scope
parent: N1
question: Which parts of browsing belong in this release?
options: [product list page, product detail page, product search]
recommended: [product list page, product detail page]
answer: product list page, product detail page
source: suggestion
by: ayse
children: [N5, N6]
out_of_scope: [product search]

## N3 · Checkout scope
parent: N1
question: Which parts of checkout belong in this release?
options: [pay by card, pay by bank transfer, checkout without an account]
recommended: [pay by card]
answer: pay by card
source: suggestion
by: ayse
children: [N7, N8, N11, N12]
out_of_scope: [pay by bank transfer, checkout without an account]

## N4 · Technology scope
parent: N1
question: Which technology choices are fixed in this release?
options: [programming language, database, hosting]
recommended: [programming language, database]
answer: programming language, database
source: suggestion
by: ayse
children: [N9, N10]
out_of_scope: [hosting]

## N5 · Products per page
parent: N2
question: How many products does the product list page show?
options: [12, 24, 48]
recommended: [24]
answer: 24
source: suggestion
by: ayse
reqs: [REQ-catalog-product-list]

## N6 · Product detail content
parent: N2
question: What does the product detail page show?
options: ["Name, price and photo", "Name, price, photo and description"]
recommended: ["Name, price and photo"]
answer: "Name, price in EUR, photo and stock status; the stock status reads Out of stock when none is left"
source: user
by: ayse
reqs: [REQ-catalog-product-detail]

## N7 · Card provider
parent: N3
question: Which provider takes the card payments?
options: [Stripe, Adyen]
recommended: [Stripe]
answer: Stripe
source: suggestion
by: ayse
reqs: [REQ-checkout-card-provider]

## N8 · Declined card
parent: N3
question: What does the user see when the card is declined?
options: ["Your card was declined", "Payment failed"]
recommended: ["Your card was declined"]
answer: ["Your card was declined"]
source: suggestion
by: ayse
reqs: [REQ-checkout-card-declined]

## N9 · Programming language
parent: N4
question: Which programming language does the code use?
options: [TypeScript 5, Python 3.12]
recommended: [TypeScript 5]
answer: TypeScript 5
source: suggestion
by: ayse
reqs: [REQ-platform-language]

## N10 · Database
parent: N4
question: Which database stores the orders?
options: [PostgreSQL 16, MySQL 8]
recommended: [PostgreSQL 16]
answer: PostgreSQL 16
source: suggestion
by: ayse
reqs: [REQ-platform-database]

## N11 · Charge currency
parent: N3
question: In which currency does checkout charge the card?
options: [EUR, USD]
audience: [ayse, mehmet, zeynep]
policy: all
deadline: 2026-12-15
decision: vote: CONFLICT-charge-currency
answer: EUR
reqs: [REQ-checkout-charge-currency]
- ayse: EUR (source: suggestion)
- mehmet: USD (source: suggestion)
- zeynep: EUR (source: suggestion)

## N12 · Order after a declined card
parent: N3
question: A card is declined at checkout. What happens to the order?
options: [the order stays unpaid, the order is cancelled]
recommended: [the order stays unpaid]
answer: the order stays unpaid
source: suggestion
by: ayse
reqs: [REQ-checkout-declined-order]

## N13 · Coverage
parent: N1
question: Which of these areas does the first release also touch?
options: [who may do it, "measurable targets such as speed, load and availability", audit and history, none of these]
recommended: [none of these]
answer: none of these
source: suggestion
by: ayse
no_requirement: The first release stays small; these areas wait for a later release.
