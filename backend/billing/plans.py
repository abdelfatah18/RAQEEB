"""Plan catalogue. PRICES AND LIMITS ARE PLACEHOLDERS - change them to your own pricing.

A limit of None means unlimited.
"""

PLANS = {
    "free": {
        "price_egp": 0,
        "limits": {"users": 2, "leads": 50, "contacts": 50, "deals": 25, "ai_requests": 10},
    },
    "pro": {
        "price_egp": 499,
        "limits": {"users": 10, "leads": 5000, "contacts": 5000, "deals": 2000, "ai_requests": 500},
    },
    "business": {
        "price_egp": 1499,
        "limits": {"users": 50, "leads": None, "contacts": None, "deals": None, "ai_requests": 5000},
    },
}

PAID_PLANS = [k for k, v in PLANS.items() if v["price_egp"] > 0]
PERIOD_DAYS = 30
