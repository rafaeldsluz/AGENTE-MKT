"""Classe base para todos os agentes do sistema."""
import time
import uuid
import structlog
from abc import ABC, abstractmethod
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from models.agent_log import AgentLog, AgentName, LogLevel

logger = structlog.get_logger(__name__)


class BaseAgent(ABC):
    """
    Contrato comum para todos os agentes.
    Cada agente implementa run() com sua lógica especializada.
    Logs de ação são persistidos automaticamente no banco.
    """

    name: AgentName

    def __init__(self, db: AsyncSession):
        self.db = db
        self.log = structlog.get_logger(self.__class__.__name__)

    async def run(self) -> dict:
        """Executa o ciclo principal do agente."""
        start = time.monotonic()
        self.log.info("agent_start", agent=self.name)
        try:
            result = await self._execute()
            elapsed_ms = (time.monotonic() - start) * 1000
            await self._persist_log(
                action="cycle_completed",
                message=f"Ciclo concluído em {elapsed_ms:.0f}ms",
                output_data=result,
                execution_time_ms=elapsed_ms,
            )
            return result
        except Exception as e:
            elapsed_ms = (time.monotonic() - start) * 1000
            self.log.error("agent_error", agent=self.name, error=str(e))
            await self._persist_log(
                action="cycle_error",
                message=str(e),
                level=LogLevel.ERROR,
                execution_time_ms=elapsed_ms,
            )
            raise

    @abstractmethod
    async def _execute(self) -> dict:
        """Lógica principal do agente — implementada por cada subclasse."""
        ...

    async def _persist_log(
        self,
        action: str,
        message: str,
        level: LogLevel = LogLevel.INFO,
        reasoning: str | None = None,
        input_data: dict | None = None,
        output_data: dict | None = None,
        campaign_id: uuid.UUID | None = None,
        product_id: uuid.UUID | None = None,
        confidence_score: float | None = None,
        execution_time_ms: float | None = None,
        tokens_used: int | None = None,
    ):
        log = AgentLog(
            agent_name=self.name,
            level=level,
            action=action,
            message=message,
            reasoning=reasoning,
            input_data=input_data,
            output_data=output_data,
            campaign_id=campaign_id,
            product_id=product_id,
            confidence_score=confidence_score,
            execution_time_ms=execution_time_ms,
            tokens_used=tokens_used,
        )
        self.db.add(log)
        await self.db.flush()
