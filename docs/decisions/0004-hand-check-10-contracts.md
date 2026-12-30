# 0004 — Hand check of 10 contracts

## Question
Is the generated answer key actually correct (truth matches contract text)?

## What was done
Ran `uv run python -m eval.hand_check` which prints 10 contracts spanning
all 8 templates (one per template plus extras). Read each contract text
and compared it to the answer-key entry (template, values, clause numbers).

Checked contracts: C031, C059, C041, C011, C049, C055, C021, C001, C032, C033.

## Result
All 10 matched: template name, every value in `values`, and expected
clause numbers/count were correct in the contract text.

One gap found: consulting_agreement.txt clause 3 had `up to {indemnity_cap}`
with no currency. The generator filled `500000`, so the text said
"up to 500000" and the amount extractor (which requires a currency code or
symbol) could not find it. The answer key listed indemnity_cap = 500000 as
truth, so evaluation would have recorded a false "miss".

## Choice
Fixed the template: `up to {currency}{indemnity_cap}`.
Regenerated data: C031 etc. now say "up to USD500000".
Updated test_consulting_agreement_fills_and_extracts to pass indemnity_cap="500000"
(the template supplies the currency now).
All 83 tests pass.

## When to look again
After Issue #21 evaluation runs on the locked set. If any field shows a
systematic miss, run the hand check on 10 more contracts from that field.
