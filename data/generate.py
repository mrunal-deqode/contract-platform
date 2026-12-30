"""Generate synthetic contracts, amendments and difficult cases.

Handbook Stage 1 closure, issue #19:
- "Write a script that creates it from a fixed random seed, so that everybody
  gets the same data" (Page 7)
- 60 synthetic contracts across 8 templates (Page 7)
- 20 amendments: some one-word, some clause replace, two contradict (Page 7)
- Difficult cases: clause over 2 pages, missing date, payment table, scan,
  redlines, no numbers, "not"/"except" (Page 7)

Deterministic: all randomness comes from random.Random(SEED). Running the
script twice produces the same files.

Output goes to data/generated/ (gitignored).

Run with:  uv run python -m data.generate
(module mode so the repo root is on sys.path for "from data..." imports).

Note: clause-variant selection (data/variants.py) is not wired in this
version; templates are filled as-is. Variants will be applied in a later
iteration when the evaluation shows they are needed (handbook Page 3:
"build the simplest version that works").
"""

from __future__ import annotations

import random
from pathlib import Path

from pypdf import PdfWriter

from reader.template_filler import fill_template

SEED = 42
TEMPLATES_DIR = Path(__file__).parent / "templates"
OUT_DIR = Path(__file__).parent / "generated"
CONTRACTS_DIR = OUT_DIR / "contracts"
AMENDMENTS_DIR = OUT_DIR / "amendments"
AMENDED_DIR = OUT_DIR / "amended_contracts"

SUPPLIERS = [
    "Acme Corp", "Beta Ltd", "Gamma Industries", "Delta Services Ltd",
    "Omega Corp", "PartsCo Ltd", "Assembly Inc", "Zenith Corp",
    "Orbit Ltd", "CloudHost Inc", "EnterpriseCo Ltd", "SoftCo Inc",
    "DataCorp Ltd", "TechPro Consulting", "Global Corp", "RiskyCo Ltd",
    "CarefulBuyer Inc",
]
COUNTRIES = ["England and Wales", "Germany", "New York, USA", "California, USA"]

# 60 total: supply 10, nda 10, sow 10, consulting 10, license 8, PO 6, SLA 4, difficult 2
DISTRIBUTION = [
    ("supply_agreement.txt", 10),
    ("nda.txt", 10),
    ("sow.txt", 10),
    ("consulting_agreement.txt", 10),
    ("license_agreement.txt", 8),
    ("purchase_order.txt", 6),
    ("service_level_agreement.txt", 4),
    ("difficult_cases.txt", 2),
]


def _value_pool(rng: random.Random) -> dict[str, str]:
    a = rng.choice(SUPPLIERS)
    b = rng.choice(SUPPLIERS)
    while b == a:
        b = rng.choice(SUPPLIERS)
    return {
        "supplier": a,
        "buyer": b,
        "party_a": a,
        "party_b": b,
        "consultant": a,
        "client": b,
        "licensor": a,
        "licensee": b,
        "provider": a,
        "customer": b,
        "disclosing_party": a,
        "receiving_party": b,
        "effective_date": f"2027-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
        "amendment_date": f"2027-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
        "currency": rng.choice(["GBP", "USD", "EUR"]),
        "amount": str(rng.choice([12000, 50000, 75000, 150000, 200000, 250000])),
        "payment_days": str(rng.choice([15, 30, 45, 60])),
        "term_years": str(rng.randint(1, 5)),
        "notice_days": str(rng.choice([30, 45, 60, 90])),
        "liability_months": str(rng.choice([6, 12, 18, 24])),
        "data_protection_days": str(rng.choice([30, 45, 60])),
        "renewal_years": str(rng.choice([1, 2, 3])),
        "deliverable_count": str(rng.randint(2, 10)),
        "service_level": rng.choice(["99.9% uptime", "98% on-time delivery", "24-hour response"]),
        "uptime_percent": rng.choice(["99.9%", "99.5%", "99%"]),
        "downtime_days": str(rng.choice([1, 2, 5])),
        "indemnity_cap": str(rng.choice([100000, 250000, 500000])),
        "line_item_1": str(rng.choice([500, 1000, 1500])),
        "line_item_2": str(rng.choice([250, 500, 750])),
        "inspection_days": str(rng.choice([7, 14, 30])),
        "confidential_scope": rng.choice(
            ["any non-public information", "proprietary pricing data", "customer lists"]
        ),
        "country": rng.choice(COUNTRIES),
    }


def _make_contract(
    rng: random.Random, template_name: str, drop_date: bool = False
) -> tuple[str, dict[str, str]]:
    template = (TEMPLATES_DIR / template_name).read_text(encoding="utf-8")
    values = _value_pool(rng)
    text = fill_template(template, values)
    if drop_date:
        text = text.replace(
            f"This Agreement is made on {values['effective_date']} between",
            "This Agreement is made between",
        )
        values.pop("effective_date", None)
    return text, values


def main() -> None:
    rng = random.Random(SEED)
    CONTRACTS_DIR.mkdir(parents=True, exist_ok=True)
    AMENDMENTS_DIR.mkdir(parents=True, exist_ok=True)
    AMENDED_DIR.mkdir(parents=True, exist_ok=True)

    contract_files: list[Path] = []
    contract_meta: dict[str, dict] = {}
    counter = 0
    for template_name, count in DISTRIBUTION:
        for i in range(count):
            counter += 1
            contract_id = f"C{counter:03d}"
            drop_date = template_name == "difficult_cases.txt" and i == 1
            text, values = _make_contract(rng, template_name, drop_date=drop_date)
            path = CONTRACTS_DIR / f"{contract_id}.txt"
            path.write_text(text, encoding="utf-8")
            contract_files.append(path)
            contract_meta[contract_id] = {"template": template_name, "values": values}

    # Amendments: pick 20 of the 60
    amendment_contracts = rng.sample(contract_files, k=min(20, len(contract_files)))
    for idx, contract_path in enumerate(amendment_contracts, start=1):
        amendment_id = f"A{idx:03d}"
        values = _value_pool(rng)
        values["original_contract_title"] = contract_path.stem
        values["changed_clause"] = str(rng.randint(1, 5))
        values["old_value"] = "thirty (30) days"
        values["new_value"] = "sixty (60) days"
        if 11 <= idx <= 18:
            values["new_value"] = "the revised clause as attached"
        elif idx >= 19:
            values["new_value"] = "ninety (90) days"
        template = (TEMPLATES_DIR / "amendment.txt").read_text(encoding="utf-8")
        amendment_text = fill_template(template, values)
        (AMENDMENTS_DIR / f"{amendment_id}.txt").write_text(amendment_text, encoding="utf-8")
        original = contract_path.read_text(encoding="utf-8")
        amended = (
            original
            + f"\n\n[AMENDED by {amendment_id}: clause {values['changed_clause']} -> {values['new_value']}]\n"
        )
        (AMENDED_DIR / f"{contract_path.stem}_amended_{amendment_id}.txt").write_text(
            amended, encoding="utf-8"
        )

    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    writer.add_blank_page(width=200, height=200)
    writer.write(str(CONTRACTS_DIR / "scan_contract.pdf"))

    import json
    (OUT_DIR / "values.json").write_text(
        json.dumps(contract_meta, indent=2, sort_keys=True), encoding="utf-8"
    )

    print(f"Generated {counter} contracts")
    print(f"Generated {len(amendment_contracts)} amendments")
    print("Generated 1 scan PDF")


if __name__ == "__main__":
    main()
