"""Configuração do Celery com Redis Broker e agendador RedBeat."""
from celery import Celery
from celery.schedules import crontab
from config.settings import settings

celery_app = Celery(
    "agentmkt",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["tasks.agent_tasks", "tasks.metric_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="America/Sao_Paulo",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "tasks.agent_tasks.*": {"queue": "agents"},
        "tasks.metric_tasks.*": {"queue": "analysis"},
    },
)

# Agendamento de tarefas periódicas via RedBeat
celery_app.conf.beat_schedule = {
    # Ciclo principal do orquestrador (a cada hora)
    "orchestrator-cycle": {
        "task": "tasks.agent_tasks.run_orchestrator_cycle",
        "schedule": crontab(minute=0),  # todo início de hora
        "options": {"queue": "agents"},
    },
    # Análise quantitativa (a cada 30 minutos)
    "quant-analysis": {
        "task": "tasks.agent_tasks.run_quant_analyst",
        "schedule": crontab(minute="*/30"),
        "options": {"queue": "analysis"},
    },
    # Detector de tendências (a cada 6 horas)
    "trend-detection": {
        "task": "tasks.agent_tasks.run_trend_detector",
        "schedule": crontab(minute=0, hour="*/6"),
        "options": {"queue": "agents"},
    },
    # Caçador de produtos (a cada 12 horas)
    "product-hunting": {
        "task": "tasks.agent_tasks.run_product_hunter",
        "schedule": crontab(minute=30, hour="*/12"),
        "options": {"queue": "agents"},
    },
    # Motor de aprendizado (diariamente às 3h)
    "learning-engine": {
        "task": "tasks.agent_tasks.run_learning_engine",
        "schedule": crontab(minute=0, hour=3),
        "options": {"queue": "analysis"},
    },
    # Agente de escala (a cada 4 horas)
    "scale-agent": {
        "task": "tasks.agent_tasks.run_scale_agent",
        "schedule": crontab(minute=0, hour="*/4"),
        "options": {"queue": "agents"},
    },
}
