from sqlalchemy.orm import Session

from app.config import settings
from app.models import Agent, AgentStatus, SecurityIncident


def heartbeat_warnings(agent: Agent) -> list[str]:
    warnings: list[str] = []
    if agent.proof_failures >= settings.proof_failures_warn:
        warnings.append(
            f"Proof-of-storage failures: {agent.proof_failures}. "
            f"Suspend at {settings.proof_failures_suspend}."
        )
    return warnings


def apply_proof_failure_policy(db: Session, agent: Agent) -> list[str]:
    warnings = heartbeat_warnings(agent)
    if agent.proof_failures >= settings.proof_failures_suspend and agent.status != AgentStatus.suspended:
        agent.status = AgentStatus.suspended
        db.add(
            SecurityIncident(
                agent_id=agent.id,
                incident_type="proof_failure_suspend",
                detail=f"Auto-suspended after {agent.proof_failures} proof failures",
            )
        )
        warnings.append("Account suspended due to repeated proof failures.")
    return warnings