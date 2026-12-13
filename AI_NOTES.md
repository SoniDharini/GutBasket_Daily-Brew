# AI_NOTES.md

## Overview

I used AI coding assistance throughout the development of Daily Brew Parts B and C to help with project architecture, implementation, debugging and testing. However, I manually reviewed the generated code and application outputs rather than accepting every AI-generated solution.

The following incidents describe actual issues identified during development.

## Three places the AI got something wrong or produced a sub-optimal solution

### 1. Incorrect preservation of the original dataset — Part C

**What the AI suggested / did:**

While generating the synthetic dataset of approximately 1,000 orders, the AI modified some of the original sample records provided in the assignment instead of preserving them.

**Why it was wrong:**

The original records were required as the foundation of the dataset. Changing customer information, order amounts, quantities and tracking details made the application inconsistent with the assignment.

**How it was caught:**

I manually searched for customer phone number `9876500011` in the dashboard and compared the displayed order history with the original sample records. The number of orders and some order details did not match the expected data.

**Fix:**

I instructed the AI to preserve the four original orders and two original support tickets without modification and generate additional synthetic records separately. The dataset was corrected and the SQLite database was rebuilt.

I verified that searching for Asha's phone number returned DB10233 and DB10231 with the correct amounts, quantities and statuses, ordered newest first.

**What I learned:**

AI-generated datasets must be validated against their original source, especially when specific records are required for assessment and testing.

### 2. Dashboard initialization failed after implementation changes — Part C

**What the AI suggested / did:**

After changes were made to the dashboard, the order search continued working, but the four summary cards and the Open Tickets section stopped displaying data.

**Why it was wrong:**

The dashboard appeared incomplete even though some backend functionality was working. Additionally, the interface displayed neither useful data nor a meaningful error message.

**How it was caught:**

I manually tested the web application and noticed that searching for a customer returned the correct orders, while the summary statistics remained empty and support tickets T501 and T502 were missing.

**Fix:**

I instructed the AI to investigate the Flask API responses, JavaScript initialization, response field mappings and database records instead of rebuilding the application.

I also requested meaningful loading, empty and error states so that future failures would be easier to identify.

After the corrections, I verified that the dashboard displayed 1,000 orders, 17 open tickets, 171 potential shipping delays and two customers with multiple open tickets.

**What I learned:**

A working backend does not guarantee a working frontend. Individual application modules and their integration must be tested separately.

### 3. Incorrect order status in refund-related replies — Part C

**What the AI suggested / did:**

The AI-generated reply service used the following conditional statement:

`if intent == "refund" or status == "returned":`

This condition selected a refund template that hardcoded the order status as returned.

**Why it was wrong:**

A refund request does not necessarily mean that an order has been returned. The logic incorrectly described delivered, shipped and packed orders as returned whenever the customer requested a refund.

It also generated refund-focused replies for returned orders even when customers only requested a general status update.

**How it was caught:**

I manually compared the actual order statuses displayed in the dashboard with the suggested customer replies.

For example:

- T510: Order DB10478 was delivered, but the reply stated that it was returned.
- T515: Order DB10931 was shipped, but the reply stated that it was returned.
- T514: The customer requested an order update, but the application generated a refund-focused response.

Further review identified seven incorrect order-status replies and one inappropriate refund-focused reply among the 17 displayed tickets.

**Fix:**

I instructed the AI to separate customer intent classification from actual order status. The corrected logic uses the database status and selects the response according to both the customer's complaint and the actual order condition.

After implementation, I manually reviewed all 17 displayed ticket replies. All 17 correctly represented their corresponding order statuses.

**What I learned:**

AI-generated business logic can contain semantic errors even when the code runs successfully. Testing must verify whether the output is logically correct, not just whether the application executes without errors.

## One decision made against an AI suggestion

### Human override — Keeping Part C deterministic

**AI suggested:**

Using AI-generated responses was considered as a possible approach for customer support reply generation.

**I chose instead:**

I decided to use deterministic, template-based replies driven by the actual order status and customer complaint intent, without making LLM calls in Part C.

**Why:**

The support tool operates on structured order and ticket information. Its responses can be generated reliably using simple business rules.

Using deterministic templates provides:

- No additional LLM API costs.
- Predictable and reproducible responses.
- Lower response latency.
- Easier automated testing.
- Reduced risk of invented tracking information or unsupported refund promises.
- Simpler maintenance and debugging.

This decision also kept Part C independent from the LLM-based implementation in Part B.

## Final reflection

AI helped accelerate development, but I remained responsible for validating the data, reviewing the generated logic and testing the application outputs.

These incidents reinforced the importance of combining AI-assisted development with manual verification, regression testing and independent engineering judgment.