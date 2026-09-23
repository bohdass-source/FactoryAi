from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.graphs.maintenance_agent import run_maintenance_agent
from app.schemas.agent import AgentRecommendation, AgentRequest


async def diagnose(session: AsyncSession, user_id: UUID, request: AgentRequest) -> AgentRecommendation:
    return await run_maintenance_agent(session, user_id, request)
