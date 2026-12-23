"""AI credit billing, available only for Copilot plans a person pays for."""
from datetime import timedelta
from urllib.parse import quote

from ..github import GitHubError

MANAGED_PLANS = {"business", "enterprise"}

FIELDS = {
    "product": "product", "sku": "sku", "model": "model", "unit_type": "unitType",
    "price_per_unit": "pricePerUnit",
    "gross_quantity": "grossQuantity", "gross_amount": "grossAmount",
    "discount_quantity": "discountQuantity", "discount_amount": "discountAmount",
    "net_quantity": "netQuantity", "net_amount": "netAmount",
    "input_tokens": "tokenInput", "output_tokens": "tokenOutput",
    "cache_read_tokens": "tokenCacheRead", "cache_write_tokens": "tokenCacheWrite",
}


def fetch_billing(client, login, since, today):
    """Return (login, {day: rows}). Items carry no date, so each day is its own request."""
    login = login or client.get("/user")["login"]
    path = f"/users/{quote(login, safe='')}/settings/billing/ai_credit/usage"
    days = {}
    day = since
    while day <= today:
        try:
            data = client.get(path, {"year": day.year, "month": day.month, "day": day.day})
        except GitHubError as error:
            if error.status in (403, 404) and error.scopes is not None and "user" not in error.scopes:
                raise GitHubError(
                    "the token needs the 'user' scope; for a gh token, run: "
                    "gh auth refresh -h github.com -s user", error.status) from None
            raise
        days[day] = [
            {column: item.get(field) for column, field in FIELDS.items()}
            for item in data.get("usageItems") or []
        ]
        day += timedelta(days=1)
    return login, days
