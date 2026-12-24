"""Current Copilot allowance, from the undocumented endpoint that editors use."""


def fetch_quota(client, now):
    """Return (login, plan, snapshot rows)."""
    data = client.get("/copilot_internal/user")
    login, plan = data.get("login"), data.get("copilot_plan")
    rows = []
    for quota_id, quota in (data.get("quota_snapshots") or {}).items():
        if not isinstance(quota, dict):
            continue
        allowance = quota.get("entitlement")
        used = quota.get("credits_used")
        remaining = quota.get("remaining")
        if used is None and allowance is not None and remaining is not None:
            used = allowance - remaining
        rows.append({
            "taken_at": now, "login": login, "plan": plan, "quota_id": quota_id,
            "unlimited": bool(quota.get("unlimited")), "used": used, "allowance": allowance,
            "reset_date": data.get("quota_reset_date"),
        })
    return login, plan, rows
