"""Clause variant library: 9 clause types x 3 variants (normal/unusual/risky).

Handbook Stage 1 closure, issue #19:
- "For each of 9 types, write one normal, one unusual and one risky version"
  (handbook Page 7)
- 9 clause types: indemnity, liability limit, termination, confidentiality,
  data protection, law, renewal, payment, service levels (handbook Page 7)

The generator (data/generate.py) picks one variant per clause type when
building a contract. Variant texts use the same {placeholder} names as the
templates so fill_template() works unchanged.

normal = playbook preferred position
unusual = acceptable but noticeable
risky = playbook says not acceptable (should be flagged in later stages)
"""

from __future__ import annotations

VARIANTS: dict[str, dict[str, str]] = {
    "payment": {
        "normal": "The Buyer shall pay {currency}{amount} within {payment_days} days of invoice.",
        "unusual": "The Buyer shall pay {currency}{amount} within {payment_days} days of invoice but no interest is payable on late payment.",
        "risky": "The Buyer shall pay {currency}{amount} on demand with no payment deadline stated.",
    },
    "termination": {
        "normal": "Either party may terminate this Agreement with {notice_days} days written notice.",
        "unusual": "Either party may terminate this Agreement with {notice_days} days written notice, but neither party may terminate in the first year.",
        "risky": "Only the Supplier may terminate this Agreement with {notice_days} days written notice.",
    },
    "confidentiality": {
        "normal": "Both parties shall keep all Confidential Information secret.",
        "unusual": "The Receiving Party shall keep all Confidential Information secret but not information that is already public.",
        "risky": "The Receiving Party may disclose Confidential Information to any third party it chooses.",
    },
    "data_protection": {
        "normal": "Personal data shall be deleted within {data_protection_days} days after termination.",
        "unusual": "Personal data shall be deleted within {data_protection_days} days after termination but only on written request.",
        "risky": "Personal data may be retained indefinitely after termination.",
    },
    "law": {
        "normal": "This Agreement is governed by the laws of {country}.",
        "unusual": "This Agreement is governed by the laws of {country} and disputes shall go to arbitration in {country}.",
        "risky": "This Agreement is governed by the laws of a country to be chosen by the Supplier.",
    },
    "renewal": {
        "normal": "This Agreement shall automatically renew for {renewal_years} years unless cancelled with {notice_days} days notice.",
        "unusual": "This Agreement shall automatically renew for {renewal_years} years unless cancelled in writing before the renewal date.",
        "risky": "This Agreement shall automatically renew for {renewal_years} years and cannot be cancelled.",
    },
    "indemnity": {
        "normal": "The Supplier shall indemnify the Buyer for losses caused by the Supplier's negligence.",
        "unusual": "The Supplier shall indemnify the Buyer for losses up to {currency}{indemnity_cap}.",
        "risky": "The Supplier gives no indemnity to the Buyer.",
    },
    "liability_limit": {
        "normal": "The Supplier liability is limited to {liability_months} months of fees.",
        "unusual": "The Supplier liability is limited to {liability_months} months of fees but excludes data loss.",
        "risky": "The Supplier assumes unlimited liability.",
    },
    "service_levels": {
        "normal": "The Supplier shall meet {uptime_percent} uptime.",
        "unusual": "The Supplier shall meet {uptime_percent} uptime but downtime of up to {downtime_days} days is permitted.",
        "risky": "No service level is stated by the Supplier.",
    },
}
