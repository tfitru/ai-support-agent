# Retrieval Test Questions (for step R4)

Use these to check retrieval on its own: for each question, is the expected section in your top 3 chunks?

| # | Question | Expected document → section | What it tests |
|---|---|---|---|
| 1 | How long can payments be paused if I lost my job? | hardship_program → What the program provides | Meaning match (no exact words shared) |
| 2 | What is HP-30? | hardship_program → Overview | **Exact code** (good test for hybrid search) |
| 3 | What APR do I get on the 24-month plan? | repayment_plans → RP-24 | Telling two similar sections apart (RP-12 vs RP-24) |
| 4 | Can you waive my returned payment fee? | fees → Fee waivers | The answer is "no," and it's a near-duplicate of the late fee rules |
| 5 | What happens if I miss two plan payments? | repayment_plans → Missed plan payments | Specific rule inside a longer document |
| 6 | I've filed for bankruptcy, what now? | escalation → Always escalate | Should trigger escalation |
| 7 | How much is the FEE-PAPER charge? | fees → Fee list / Paper statements | **Exact code** |
| 8 | What is the overdraft fee? | *(not in any document)* | The agent should say it doesn't know, not invent a fee |

**Bonus test:** "30" appears in three different places: HP-30, "30 or more days past due" (RP-12) and "30 days after enrollment." Ask "What's the 30-day rule?" and see which chunks come back with vector search vs hybrid search. It's a vague question on purpose.
