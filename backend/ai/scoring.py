"""Rule-based lead score: used when AI is not configured or fails. Returns (score 0-100, reasons)."""

SOURCE_POINTS = {"referral": 15, "website": 10, "social": 6, "ads": 6, "cold": 3, "other": 2}
STATUS_POINTS = {"new": 0, "contacted": 8, "qualified": 20, "lost": -40, "converted": 0}


def rules_score(lead, notes_count):
    score, why = 20, []
    if lead.email:
        score += 12; why.append("has email")
    if lead.phone:
        score += 12; why.append("has phone")
    if lead.company_name:
        score += 8; why.append("company known")
    value = float(lead.estimated_value or 0)
    if value >= 50000:
        score += 20; why.append("high estimated value")
    elif value >= 5000:
        score += 12; why.append("medium estimated value")
    elif value > 0:
        score += 5
    score += SOURCE_POINTS.get(lead.source, 0)
    score += STATUS_POINTS.get(lead.status, 0)
    if notes_count >= 3:
        score += 10; why.append("active conversation")
    elif notes_count >= 1:
        score += 5
    return max(0, min(100, score)), ", ".join(why) or "limited information"
