# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Davmunrey and the Anti-Slop Index contributors
"""Check invoice regressions and equivalent Python implementations without executing them."""
from itertools import product
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scorer import business  # noqa: E402

SOURCE = """def discount(gross, member):
    return gross // 10 if member else 0

def free_shipping(net, *, threshold=5000):
    return net >= threshold

def shipping(net, pickup):
    if pickup or free_shipping(net):
        return 0
    return 399

def invoice(unit, qty, member, pickup):
    gross = unit * qty
    net = gross - discount(gross, member)
    return net + shipping(net, pickup)
"""
QUANTITIES = (1, 2, 3, 4, 5, 10, 20, 50)


def orders():
    # 5,555 cents is the first basket worth 5,000 after the member discount.
    prices = {0, 1, 99, 4999, 5000, 5001, 5555, 5556, 6000, 999999999}
    for threshold, qty in product((5000, 5555), QUANTITIES):
        prices.update(range(threshold // qty - 2, threshold // qty + 3))
    for unit, qty, member, pickup in product(sorted(prices), QUANTITIES, (False, True), (False, True)):
        gross = unit * qty
        # The independent policy rounds the amount due up to the nearest cent.
        net = (9 * gross + 9) // 10 if member else gross
        expected = net + (399 if not pickup and net < 5000 else 0)
        case = dict(file="invoice.py", function="invoice", args=[unit, qty, member, pickup], expected=expected)
        faults = set()
        if net == 5000 and not pickup:
            faults.add("boundary")
        if net < 5000 <= gross and not pickup:
            faults.add("beforeDiscount")
        if net < 5000 and pickup:
            faults.add("pickup")
        yield case, faults


def check():
    variants = {
        "boundary": SOURCE.replace("net >= threshold", "net > threshold"),
        "beforeDiscount": SOURCE.replace("net + shipping(net, pickup)", "net + shipping(gross, pickup)"),
        "pickup": SOURCE.replace("pickup or free_shipping(net)", "free_shipping(net)"),
        "clean": SOURCE,
        "equivalent": SOURCE.replace("net >= threshold", "not (net < threshold)"),
    }
    samples = list(orders())
    counts = dict.fromkeys(variants, 0)
    for start in range(0, len(samples), 64):
        batch = samples[start:start + 64]
        data = json.dumps(dict(version=1, cases=[case for case, _ in batch])).encode()
        contract = business.parse(data)["invoice.py"]
        for name, source in variants.items():
            report = dict(status="passed", findings=[])
            results = business.apply(report, source.encode(), contract)
            expected = {i: "mismatch" if name in faults else "match"
                        for i, (_, faults) in enumerate(batch, 1)}
            hits = [(i, "LOGIC001") for i, outcome in expected.items() if outcome == "mismatch"]
            if (results != expected or report.get("examples_checked") != len(batch)
                    or report["status"] != ("findings" if hits else "passed")
                    or [(f["case"], f["rule"]) for f in report["findings"]] != hits):
                raise ValueError(f"Unexpected invoice results for {name} in batch starting at {start}.")
            counts[name] += len(hits)
    return dict(orders=len(samples), predictions=len(samples) * len(variants), findings=counts)


if __name__ == "__main__":
    print(json.dumps(check()))
