#!/bin/bash
# =============================================================================
# TechSupport AI - Full AWS Deployment Script
# =============================================================================
# This script:
# 1. Initializes Terraform and creates infrastructure
# 2. Builds and pushes Docker image to ECR
# 3. Builds and deploys frontend to S3
# 4. Invalidates CloudFront cache
# =============================================================================

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}   TechSupport AI - AWS Deployment${NC}"
echo -e "${BLUE}========================================${NC}"

# Check required tools
check_requirements() {
    echo -e "\n${YELLOW}Checking requirements...${NC}"
    
    command -v terraform >/dev/null 2>&1 || { echo -e "${RED}Terraform is required but not installed.${NC}"; exit 1; }
    command -v aws >/dev/null 2>&1 || { echo -e "${RED}AWS CLI is required but not installed.${NC}"; exit 1; }
    command -v docker >/dev/null 2>&1 || { echo -e "${RED}Docker is required but not installed.${NC}"; exit 1; }
    command -v node >/dev/null 2>&1 || { echo -e "${RED}Node.js is required but not installed.${NC}"; exit 1; }
    
    echo -e "${GREEN}✓ All requirements met${NC}"
}

# Check if terraform.tfvars exists
check_tfvars() {
    if [ ! -f "$SCRIPT_DIR/terraform.tfvars" ]; then
        echo -e "${RED}Error: terraform.tfvars not found!${NC}"
        echo -e "Please copy terraform.tfvars.example to terraform.tfvars and fill in your values:"
        echo -e "  cp terraform/terraform.tfvars.example terraform/terraform.tfvars"
        exit 1
    fi
}

# Initialize and apply Terraform
deploy_infrastructure() {
    echo -e "\n${YELLOW}Step 1: Deploying AWS Infrastructure...${NC}"
    
    cd "$SCRIPT_DIR"
    
    # Initialize Terraform
    echo -e "${BLUE}Initializing Terraform...${NC}"
    terraform init
    
    # Plan and apply
    echo -e "${BLUE}Planning infrastructure changes...${NC}"
    terraform plan -out=tfplan
    
    echo -e "${BLUE}Applying infrastructure changes...${NC}"
    terraform apply tfplan
    
    # Get outputs
    export FRONTEND_BUCKET=$(terraform output -raw frontend_bucket_name)
    export CLOUDFRONT_DIST_ID=$(terraform output -raw cloudfront_distribution_id)
    export ECR_REPO_URL=$(terraform output -raw ecr_repository_url)
    export BACKEND_URL=$(terraform output -raw backend_url)
    export FRONTEND_URL=$(terraform output -raw frontend_url)
    
    echo -e "${GREEN}✓ Infrastructure deployed${NC}"
    echo -e "  Frontend Bucket: $FRONTEND_BUCKET"
    echo -e "  ECR Repository: $ECR_REPO_URL"
    echo -e "  Backend URL: $BACKEND_URL"
}

# Build and push Docker image
deploy_backend() {
    echo -e "\n${YELLOW}Step 2: Building and deploying backend...${NC}"
    
    cd "$PROJECT_ROOT/backend"
    
    # Get AWS account ID and region
    AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
    AWS_REGION=$(aws configure get region || echo "us-east-1")
    
    # Login to ECR
    echo -e "${BLUE}Logging into ECR...${NC}"
    aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com
    
    # Build Docker image for linux/amd64 (App Runner requirement)
    echo -e "${BLUE}Building Docker image (linux/amd64)...${NC}"
    docker buildx build --platform linux/amd64 -t $ECR_REPO_URL:latest --push .
    
    echo -e "${GREEN}✓ Backend deployed to ECR${NC}"
    echo -e "${BLUE}App Runner will automatically deploy the new image${NC}"
}

# Build and deploy frontend
deploy_frontend() {
    echo -e "\n${YELLOW}Step 3: Building and deploying frontend...${NC}"
    
    cd "$PROJECT_ROOT/frontend"
    
    # Install dependencies
    echo -e "${BLUE}Installing dependencies...${NC}"
    npm install
    
    # Create production .env
    echo -e "${BLUE}Creating production environment...${NC}"
    echo "VITE_API_URL=$BACKEND_URL/api" > .env.production
    
    # Build
    echo -e "${BLUE}Building frontend...${NC}"
    npm run build
    
    # Deploy to S3
    echo -e "${BLUE}Uploading to S3...${NC}"
    aws s3 sync dist/ s3://$FRONTEND_BUCKET/ --delete
    
    # Invalidate CloudFront cache
    echo -e "${BLUE}Invalidating CloudFront cache...${NC}"
    aws cloudfront create-invalidation --distribution-id $CLOUDFRONT_DIST_ID --paths "/*"
    
    echo -e "${GREEN}✓ Frontend deployed${NC}"
}

# Print summary
print_summary() {
    echo -e "\n${GREEN}========================================${NC}"
    echo -e "${GREEN}   Deployment Complete! 🚀${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo -e ""
    echo -e "${BLUE}Frontend URL:${NC} $FRONTEND_URL"
    echo -e "${BLUE}Backend API:${NC}  $BACKEND_URL"
    echo -e ""
    echo -e "${YELLOW}Custom Domain Setup:${NC}"
    echo -e "To add a custom domain, create CNAME records:"
    echo -e "  • app.yourdomain.com  → $(terraform -chdir=$SCRIPT_DIR output -raw cname_record)"
    echo -e "  • api.yourdomain.com  → $(terraform -chdir=$SCRIPT_DIR output -raw api_cname_record)"
    echo -e ""
    echo -e "${YELLOW}Note:${NC} CloudFront distribution may take 5-10 minutes to fully propagate."
}

# Main execution
main() {
    check_requirements
    check_tfvars
    deploy_infrastructure
    deploy_backend
    deploy_frontend
    print_summary
}

# Run main function
main "$@"
