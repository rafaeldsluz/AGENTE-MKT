#!/bin/bash
# Script de deploy para VPS Linux (Hostinger)
# Uso: ./scripts/deploy.sh [IP_DO_VPS]
set -e

VPS_IP="${1:-SEU_IP_VPS_AQUI}"
VPS_USER="root"
PROJECT_DIR="/opt/agentmkt"
SSH_KEY="~/.ssh/id_rsa"

echo "=== Agent MKT — Deploy para VPS ==="
echo "VPS: ${VPS_USER}@${VPS_IP}"

# 1. Copiar arquivos para o VPS (excluindo node_modules e __pycache__)
echo "[1/5] Sincronizando arquivos..."
rsync -avz --progress \
  --exclude='node_modules' \
  --exclude='__pycache__' \
  --exclude='.env' \
  --exclude='*.pyc' \
  --exclude='.git' \
  -e "ssh -i ${SSH_KEY}" \
  . "${VPS_USER}@${VPS_IP}:${PROJECT_DIR}/"

# 2. Conectar ao VPS e executar comandos de deploy
echo "[2/5] Conectando ao VPS..."
ssh -i "${SSH_KEY}" "${VPS_USER}@${VPS_IP}" << 'ENDSSH'
  set -e
  cd /opt/agentmkt

  # Instalar Docker se necessário
  if ! command -v docker &> /dev/null; then
    echo "Instalando Docker..."
    curl -fsSL https://get.docker.com | sh
    systemctl enable docker
    systemctl start docker
  fi

  # Instalar Docker Compose se necessário
  if ! command -v docker compose &> /dev/null; then
    echo "Instalando Docker Compose..."
    apt-get install -y docker-compose-plugin
  fi

  # Verificar se .env existe
  if [ ! -f .env ]; then
    echo "ERRO: Arquivo .env não encontrado! Copie .env.example para .env e preencha as variáveis."
    exit 1
  fi

  echo "[3/5] Parando containers antigos..."
  docker compose down --remove-orphans || true

  echo "[4/5] Build e inicialização..."
  docker compose build --no-cache
  docker compose up -d

  echo "[5/5] Executando migrations..."
  sleep 5
  docker compose exec -T backend alembic upgrade head || echo "Aviso: migration falhou (tabelas podem já existir)"

  echo ""
  echo "=== Deploy concluído! ==="
  echo "API: http://${HOSTNAME}"
  echo "Dashboard: http://${HOSTNAME}"
  echo "Flower: http://${HOSTNAME}:5555"
  echo ""
  docker compose ps
ENDSSH

echo "Deploy finalizado com sucesso!"
