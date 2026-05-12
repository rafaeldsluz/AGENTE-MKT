-- Script de inicialização do banco de dados AgentMKT
-- Este arquivo é executado automaticamente pelo Docker na primeira execução

-- Extensão para UUIDs
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Extensão para análise de texto
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Índice full-text para busca em produtos
-- (tabelas criadas pelo SQLAlchemy/Alembic na inicialização)

SELECT 'AgentMKT database initialized successfully' AS status;
