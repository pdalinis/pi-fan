"""Additional synthetic records from domains outside the pilot."""

from routing.spec import spec


def holdout(group):
    files, gold = {}, {}
    for i in range(10):
        name = f"record-{i:02}.txt"
        if group == "changes":
            prompt = (
                "Extract version (latest stable release), feature (name of the feature enabled by default in that version) "
                "and issue (integer for the issue that enabled it, null when absent). "
                "Exclude release candidates, rollbacks and disabled features. Keep punctuation and leading v."
            )
            schema = spec(version="string", feature="string", issue="integer")
            version = f"v3.{9 + i}.2"
            feature = ["Auto save", "row/merge", "unicode:fold", "open-tab", "Lines+"][i % 5]
            issue = 923 + 11 * i if i % 3 else None
            change = (
                f"{version} stable. Enable {feature} by default"
                + (f" (#{issue})." if issue else ". No issue linked.")
                + " Ticket #744 adds an experimental option that stays off."
            )
            extra = f"v3.{10 + i}.0-rc1: defaults to quick start (#997)."
            old = f"v3.{8 + i}.9 stable enabled Quick-old under #776."
            reverted = f"v3.{9 + i}.3 was rolled back. Had enabled regex (#825)."
            lines = [extra, old, reverted, change]
            offset = i % 4
            body = "\n".join(lines[offset:] + lines[:offset])
            result = {"version": version, "feature": feature, "issue": issue}
        else:
            assert group == "routes"
            prompt = (
                "Extract route (the active train code), destination (last stop currently served) and seats "
                "(remaining bookable seats on that train). Apply confirmed changes in chronological order based on update numbers. "
                "Ignore tentative changes, replaced trains and standby requests. Preserve punctuation and case."
            )
            schema = spec(route="string", destination="string", seats="integer")
            route = f"T-{6 + i:03}"
            destination = ["Oak", "Hill East", "St. Anne", "River", "Pond"][i % 5]
            seats = 93 + 3 * i
            blocked = 3 + i
            sold = 54 + i * 2
            back = i % 4
            lines = [
                f"Update 4. {route} now terminates at {destination}. {back} sold tickets refunded and available again.",
                f"Update 3. {route}: {sold} sold. An additional {blocked} previously unsold seats are now blocked.",
                f"Update 2. {route} replaces T{6 + i:03}. {seats} seats. Original terminal Lime.",
                f"Update 1. T{6 + i:03} bound for Pine, 80 seats unsold. Standby list 15.",
                "Update 5. Tentative only: extend to Rye and add 20 seats.",
            ]
            if i % 2:
                lines.reverse()
            body = "\n".join(lines)
            result = {"route": route, "destination": destination, "seats": seats - blocked - sold + back}
        files[name] = body
        gold[name] = result
    return prompt, schema, files, gold
