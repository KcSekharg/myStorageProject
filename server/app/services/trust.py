from datetime import datetime, timedelta

from app.models import Agent, TrustTier


def recompute_trust_tier(agent: Agent) -> TrustTier:
    if agent.kyc_verified and agent.qualified_at:
        days = (datetime.utcnow() - agent.qualified_at).days
        if days >= 30 and agent.proof_failures == 0:
            agent.trust_tier = TrustTier.premier
            return TrustTier.premier
        agent.trust_tier = TrustTier.verified
        return TrustTier.verified
    agent.trust_tier = TrustTier.standard
    return TrustTier.standard


def trust_score_multiplier(tier: TrustTier) -> float:
    return {
        TrustTier.standard: 1.0,
        TrustTier.verified: 1.15,
        TrustTier.premier: 1.25,
    }.get(tier, 1.0)


def reliability_factor(agent: Agent) -> float:
    if agent.proof_failures >= 3:
        return 0.0
    if agent.proof_failures == 2:
        return 0.5
    if agent.proof_failures == 1:
        return 0.85
    return 1.0