#!/bin/bash
# =============================================================================
# Quick Deploy - Backend Only
# =============================================================================
# Use this to redeploy just the backend after code changes
# =============================================================================

set -e

YELLOW='\033[1;33m'
BLUE='\033[0;34m'
GREEN='\033[0;32m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo -e "${BLUE}Redeploying Backend...${NC}"

cd "$SCRIPT_DIR"

# Get ECR URL from Terraform
ECR_REPO_URL=$(terraform output -raw ecr_repository_url)
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
AWS_REGION=$(aws configure get region || echo "us-east-1")

cd "$PROJECT_ROOT/backend"

# Login to ECR
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

# Build and push
echo -e "${YELLOW}Building Docker image...${NC}"
docker buildx build --platform linux/amd64 -t $ECR_REPO_URL:latest --push .

echo -e "${GREEN}✓ Backend deployed! App Runner will auto-deploy in ~1 minute${NC}"
