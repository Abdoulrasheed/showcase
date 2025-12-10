#!/bin/bash
# =============================================================================
# Quick Deploy - Frontend Only
# =============================================================================
# Use this to redeploy just the frontend after code changes
# =============================================================================

set -e

YELLOW='\033[1;33m'
BLUE='\033[0;34m'
GREEN='\033[0;32m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo -e "${BLUE}Redeploying Frontend...${NC}"

cd "$SCRIPT_DIR"

# Get values from Terraform
FRONTEND_BUCKET=$(terraform output -raw frontend_bucket_name)
CLOUDFRONT_DIST_ID=$(terraform output -raw cloudfront_distribution_id)
BACKEND_URL=$(terraform output -raw backend_url)

cd "$PROJECT_ROOT/frontend"

# Update production env
echo "VITE_API_URL=$BACKEND_URL/api" > .env.production

# Build
echo -e "${YELLOW}Building frontend...${NC}"
npm run build

# Upload to S3
echo -e "${YELLOW}Uploading to S3...${NC}"
aws s3 sync dist/ s3://$FRONTEND_BUCKET/ --delete

# Invalidate CloudFront
echo -e "${YELLOW}Invalidating CloudFront cache...${NC}"
aws cloudfront create-invalidation --distribution-id $CLOUDFRONT_DIST_ID --paths "/*"

echo -e "${GREEN}✓ Frontend deployed! May take a few minutes to propagate.${NC}"
