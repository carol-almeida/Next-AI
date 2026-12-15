from src.references import normalize_name_key


def identify_requester(
    request: dict,
    references: dict
) -> dict:

    channel = request["channel"]

    if channel == "slack":

        identifier = request.get(
            "requester_slack_id"
        )

        matches = references[
            "requesters_by_slack"
        ].get(identifier, [])

        identification_method = "slack_id"

    elif channel in {"csv", "email"}:

        identifier = request.get(
            "requester_email"
        )

        matches = references[
            "requesters_by_email"
        ].get(identifier, [])

        identification_method = "email"

    else:

        matches = []
        identification_method = None

    result = {
        **request,
        "official_name": None,
        "official_email": None,
        "official_area": None,
        "identification_method": identification_method,
        "identification_issues": []
    }

    # Unknown requester

    if not matches:

        result["identification_status"] = "unknown"

        result["identification_issues"].append(
            "Requester not found in registry"
        )

        return result

    # Ambiguous identity

    if len(matches) > 1:

        result["identification_status"] = "ambiguous"

        result["identification_issues"].append(
            "Multiple matching requesters"
        )

        return result

    # Official requester information

    requester = matches[0]

    result["official_name"] = requester["nome"]
    result["official_email"] = requester["email"]
    result["official_area"] = requester["area"]

    # Name consistency

    declared_name = normalize_name_key(
        request.get("requester_name")
    )

    official_name = normalize_name_key(
        requester["nome"]
    )

    if declared_name and declared_name != official_name:

        result["identification_issues"].append(
            "Declared name differs from registered name"
        )

    # Area consistency

    declared_area = normalize_name_key(
        request.get("declared_area")
    )

    official_area = normalize_name_key(
        requester["area"]
    )

    if declared_area and declared_area != official_area:

        result["identification_issues"].append(
            "Declared area differs from registered area"
        )

    if result["identification_issues"]:

        result["identification_status"] = "conflict"

    else:

        result["identification_status"] = "identified"

    return result