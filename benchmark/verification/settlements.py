"""Independent synthetic statements with redundant totals in cents."""

from routing.spec import spec

RULES = {
    "fields": {
        "label": {"source": True, "nonempty": True},
        "net": {"minimum": 0},
        "tax": {"minimum": 0},
        "gross": {"minimum": 0},
        "status": {"enum": ["paid", "due"]},
    },
    "compare": [{"left": "tax", "op": "<=", "right": "net"}],
    "sums": [{"fields": ["net", "tax"], "total": "gross"}],
}


def settlement_schema(enhanced):
    s = spec(label="string", net="integer", tax="integer", gross="integer", status="string")
    if enhanced:
        for key in ("net", "tax", "gross"):
            s["properties"][key] = {"type": "integer", "minimum": 0}
        s["properties"]["label"] = {"type": "string", "minLength": 5, "maxLength": 5}
        s["properties"]["status"] = {"type": "string", "enum": ["paid", "due"]}
    return s


def settlements(edited=False):
    prompt = (
        "Extract the final receipt after corrections. Return label (the five-character code exactly), net, tax, gross (all integer cents), and status (paid or due). "
        "Gross equals net plus tax. Apply one pre-tax credit per receipt. Tax applies to net after credits. Round tax once to the nearest cent, half up. "
        "Ignore estimates and earlier receipts. Keep tax even on unpaid orders."
    )
    files = {}
    truth = {}
    for i in range(12):
        label = f"{i:04}X"
        price = 175 + 37 * i + (23 if edited and i in (0, 4) else 0)
        units = 3 + (i % 5)
        rate = [725, 875, 500, 0][i % 4]
        credit = 49 + i * 13
        net = price * units - credit
        tax = (net * rate + 5000) // 10000
        gross = net + tax
        status = "paid" if i % 3 else "due"

        def money(n):
            return f"${n // 100}.{n % 100:02}"

        status_line = "Settled by card." if status == "paid" else "Card payment pending."
        extra = [
            f"Register shows final total {money(gross)}.",
            f"Receipt shows final tax {money(tax)}.",
            f"Final subtotal after credit {money(net)}.",
            "No additional charges.",
        ][i % 4]
        text = (
            f"Superseded code {label}0: 3 units at $8.00 each. Paid. "
            f"Final receipt {label}: {units} units at {money(price)} each. "
            f"Pre-tax discount {money(credit)}. Tax {rate / 100:.2f}%. {extra} {status_line} "
            f"Old estimate only: total {money(gross + 37)}, tax {money(tax + 12)}."
        )
        name = f"receipt-{i:02}.txt"
        files[name] = text
        truth[name] = {"label": label, "net": net, "tax": tax, "gross": gross, "status": status}
    return prompt, files, truth
