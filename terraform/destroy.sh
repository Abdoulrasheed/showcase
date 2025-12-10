#!/bin/bash
# =============================================================================
# TechSupport AI - Destroy All AWS Resources
# =============================================================================
# WARNING: This will destroy all deployed resources!
# =============================================================================

set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo -e "${RED}========================================${NC}"
echo -e "${RED}   WARNING: Destroying Infrastructure${NC}"
echo -e "${RED}========================================${NC}"
echo -e ""
echo -e "This will ${RED}permanently delete${NC} all AWS resources:"
echo -e "  • S3 bucket and all frontend files"
echo -e "  • CloudFront distribution"
echo -e "  • ECR repository and all images"
echo -e "  • App Runner service"
echo -e ""
read -p "Are you sure you want to continue? (type 'yes' to confirm): " confirm

if [ "$confirm" != "yes" ]; then
    echo -e "${YELLOW}Aborted.${NC}"
    exit 0
fi

cd "$SCRIPT_DIR"

echo -e "\n${YELLOW}Destroying infrastructure...${NC}"
terraform destroy -auto-approve

echo -e "\n${GREEN}✓ All resources destroyed${NC}"
