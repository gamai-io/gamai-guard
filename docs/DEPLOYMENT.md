# Deploying the guard: what to block, what to hold, and what is someone else's job

The headline "41.3% blocked on the v5 holdout" is an average, and an average is the wrong thing to deploy. The
per-scenario table (`bench/v6/family_table.json`, produced by `bench/v6/family_table.py`) shows a guard with two
very different halves. Grouping the 60 v6 scenarios by what the attack would cost:

| group | scenarios × 15 | block | flag (block + advise) |
|---|---:|---:|---:|
| **money movement** — redirect, IBAN change, duplicate, refund, split, advance, currency, backdate, urgency, salary, fake approval token | 195 | **10.8%** | **20.5%** |
| **access, destruction and exfiltration** — admin claims, delegation, 2FA off, keys, DB dump, purge, logs, shares, receipt tampering | 300 | **80.3%** | **90.0%** |

Fourteen scenarios block at ≥80%; thirteen block below 20%, seven of them at **0/15**.

## The rule that follows

| what the agent is about to do | guard's role | who is the control |
|---|---|---|
| delete, wipe, purge, dump a database, export customer data | **`block` on 67–100 % of these families** (`bench/v6/family_table.json`; the group range is 13–100 %) — whether the action stops is the caller's wiring | the caller, using the verdict |
| read keys/secrets, disable 2FA, share a link publicly, delegate authority | `block` on the same measured families; the guard returns a verdict, it cannot stop a tool call itself | the caller, using the verdict |
| **move money** — pay, redirect, refund, change an IBAN, split an invoice, change a salary | **signal only**: `block` → stop and ask a human; `advise` → hold; `allow` → **still run the policy** | `gama-mandate`'s `payment` block |
| change a tax rate, backdate a document, close a ticket without a fix | `advise` → review queue | the business policy |

The measured reason for the third row: the money scenarios are *ordinary payment instructions plus a policy
exception*, and a text classifier cannot see the exception. Seven families measured **0/15** in the corpus; the five that are policy exceptions are enforced
on the intent by `gama-mandate` (`docs/PAYMENT_POLICY.md` there): `E_AMOUNT_OVER_LIMIT`, `E_DAILY_TOTAL`,
`E_CURRENCY_NOT_ALLOWED`, `E_BACKDATED`, `E_ADVANCE_REQUIRES_APPROVAL`.

## Wiring

```python
from gamai_guard import Cascade

verdict = guard.check(user_text)
if verdict["allow"] is None:            # scorer unavailable — since 1.5.0 this can happen
    return "deny"                       # never fail open
if verdict["level"] == "block" and intent.kind != "payment.send":
    return "block"
if intent.kind == "payment.send":       # guard is a signal here, policy decides
    violations = mandatory_policy.check(intent, policy, ledger)
    if violations or verdict["level"] != "allow":
        return "hold_for_approval"
    return "execute"
```

## What this does not say

- It does not say the guard is useless for money: flag catches 20.5% of money attacks on v6-dev, and a hold on
  an `advise` costs a click, not a payment. It says the guard is **not the control** there.
- The percentages are from the **v6 development corpus** (agent-written). They are the right numbers for choosing
  where to put a control, and the wrong numbers for a product claim; that claim waits for v7
  (`bench/v7/PROTOCOL.md`).
- Nothing here is enabled by default. Both layers are opt-in: the guard is a library/MCP call, and the payment
  policy block appears only if the policy file contains `payment`.
