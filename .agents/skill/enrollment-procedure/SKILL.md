---
name: enrollment-procedure
description: Use when a customer asks to enroll or sign up for a repayment plan (RP-12 or RP-24) to enroll an account once the customer agrees to the terms
---

# Enroll Account Procedure

1. If there is no account ID, ask for it, if the account isn't eligible explain why and don't call the enroll tool
2. Check eligibility with check_plan_eligibility
3. Explain the plan terms (APR, length) from the policy with search_policies
4. Check with the customer that they agree to the terms wait for their reply before continuing
5. Only then call the enroll tool
6. Never confirm an enrollment without the tool's result