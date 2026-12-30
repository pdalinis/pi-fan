"""Generate synthetic records and answer keys without model calls."""

from routing.spec import spec

from batch_review.holdout import holdout

GROUPS = ["shifts", "returns", "permits"]


def dataset(group):
    if group in ("changes", "routes"):
        return holdout(group)
    files = {}
    gold = {}
    for i in range(10):
        code = f"Q-{i:03}"
        old = f"Q{i:03}"
        if group == "shifts":
            prompt = "Extract code (the final operator ID), minutes (paid working minutes including extensions, excluding unpaid breaks), and location (site code or null if unspecified). Times use a 24-hour clock. Shifts may cross midnight. Ignore preliminary schedules."
            schema = spec(code="string", minutes="integer", location="string")
            start = 21 * 60 + 23 + 11 * i
            duration = 135 + 37 * i
            pause = 10 + 3 * i
            extra = 12 if i % 2 else 0
            site = f"DE-{i}" if i % 4 else None

            def clock(n):
                return f"{(n // 60) % 24:02}:{n % 60:02}"

            body = (
                f"Preliminary schedule {old}: 08:30 to 14:00 at ZZ. Final operator ID {code}. "
                f"Clock in {clock(start)}, out {clock(start + duration)}. Unpaid break {pause} minutes. "
                f"Approved paid extension after clock-out: {extra} minutes. "
                + (f"Site {site}." if site else "Site pending.")
            )
            result = {"code": code, "minutes": duration - pause + extra, "location": site}
        elif group == "returns":
            prompt = "Return code (approved consignment ID), accepted (total accepted individual items), and refund (integer cents after a single restocking charge). Count only accepted returns. Round the percentage charge to the nearest cent half up. Ignore forecasts."
            schema = spec(code="string", accepted="integer", refund="integer")
            packs = 4 + i
            size = 3 + i % 4
            damaged = i % 3 + 1
            units = packs * size - damaged
            price = 129 + 19 * i
            rate = [7, 5, 10, 15][i % 4]
            full = units * price
            body = (
                f"Forecast {old}: 90 units, refund $90. Approved consignment {code} received {packs} boxes of {size}. "
                f"{damaged} individual damaged items rejected, all remaining items accepted. Price {price} cents per item. "
                f"Deduct {rate}% of total accepted value once. Shipping was free."
            )
            result = {"code": code, "accepted": units, "refund": full - (full * rate + 50) // 100}
        elif group == "permits":
            prompt = "Extract code (active permit ID on June 15), owner (exact team name on that date), and zone (area number, null when unspecified). Later-effective changes have no effect on that date. Ignore proposed amendments. All dates are in the same year."
            schema = spec(code="string", owner="string", zone="integer")
            name = ["Quartz", "Oak", "Fir", "Pine", "East Bay"][i % 5]
            area = i + 2 if i % 3 else None
            day = 11 + i
            body = (
                f"May 1 permit {old} for Team Amber. June {day} transfer to Team {name} under new permit {code}. "
                "Zone unchanged. "
                + (f"Both permits cover area {area}." if area else "Zone not set.")
                + " Proposal only: Team North in area 32 from June 2. July 1 transfer to Team Blue."
            )
            result = {
                "code": code if day <= 15 else old,
                "owner": "Team " + (name if day <= 15 else "Amber"),
                "zone": area,
            }
        else:
            raise ValueError(group)
        path = f"record-{i:02}.txt"
        files[path] = body
        gold[path] = result
    return prompt, schema, files, gold
