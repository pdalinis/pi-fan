"""Additional domains reserved for checking the schema reminder experiment."""


def holdout(kind):
    files = {}
    truth = {}
    for i in range(10):
        name = f"item-{i:02}.txt"
        if kind == "museum":
            prompt = (
                "Return label (the accession number), capacity (total works in the collection) and count "
                "(works on display now). Ignore proposals and visiting loans. Preserve punctuation and leading zeros."
            )
            label = f"X-{i:03}"
            capacity = 40 + 7 * i
            count = capacity - 12 - i
            body = [
                f"Accession {label}. {capacity} works owned. {12 + i} in storage, remainder shown. Loan L3 adds 4.",
                f"Visiting {i:04}: 25 works. Permanent accession {label} shows {count} out of {capacity}.",
                f"Accession {label}: {count + 2} exhibited, 2 since removed. Collection size {capacity}.",
                f"Plan {label}-B: add 30 works. Current accession {label}. {count} exhibited, {12 + i} stored.",
            ][i % 4]
        else:
            assert kind == "flights"
            prompt = (
                "Return label (the operating flight number), capacity (seats available for sale after blocked seats), "
                "and count (confirmed bookings net of cancellations). Ignore codeshares and standby lists."
            )
            label = f"BR{i:03}"
            capacity = 122 + 3 * i
            count = capacity - i * 2
            body = [
                f"Operating flight {label}, marketed as L{i:03}. Seats {capacity + 6}, six blocked. Confirmed {count}.",
                f"Flight {label}. {capacity} seats, none blocked. Bookings {count + 1} then one cancelled. Waitlist 12.",
                f"Codeshare DD-{i}: 8 on standby. Operator flight {label}: capacity {capacity}, confirmed {count}.",
                f"Operating flight {label}. All {capacity} seats booked before {2 * i} cancellations. No blocked seats.",
            ][i % 4]
        files[name] = body
        truth[name] = {"label": label, "capacity": capacity, "count": count}
    return prompt, files, truth
