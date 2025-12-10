# TechSupport AI - AWS Deployment

This directory contains Terraform infrastructure and deployment scripts for deploying TechSupport AI to AWS.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              AWS Cloud                                       │
│                                                                             │
│  ┌─────────────────────┐         ┌─────────────────────────────────────┐   │
│  │    CloudFront       │         │          App Runner                  │   │
│  │   Distribution      │         │    ┌─────────────────────────┐      │   │
│  │                     │         │    │   Django Backend        │      │   │
│  │  ┌──────────────┐   │   API   │    │   - Django Ninja API    │      │   │
│  │  │   React      │   │ ──────► │    │   - Bedrock Integration │      │   │
│  │  │   Frontend   │   │         │    │   - MCP Client          │      │   │
│  │  └──────────────┘   │         │    └─────────────────────────┘      │   │
│  └─────────┬───────────┘         └──────────────┬──────────────────────┘   │
│            │                                     │                          │
│            ▼                                     ▼                          │
│  ┌─────────────────────┐         ┌─────────────────────────────────────┐   │
│  │     S3 Bucket       │         │         AWS Bedrock                  │   │
│  │  (Static Assets)    │         │     (Claude 3 Haiku)                 │   │
│  └─────────────────────┘         └─────────────────────────────────────┘   │
│                                                                             │
│  ┌─────────────────────┐                                                    │
│  │   ECR Repository    │                                                    │
│  │  (Docker Images)    │                                                    │
│  └─────────────────────┘                                                    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
                                       │
                                       ▼
                          ┌─────────────────────────┐
                          │      MCP Server         │
                          │  (External Service)     │
                          └─────────────────────────┘
```

## Prerequisites

1. **Terraform** >= 1.0
   ```bash
   brew install terraform
   ```

2. **AWS CLI** configured with credentials
   ```bash
   brew install awscli
   aws configure
   ```

3. **Docker Desktop** (running)
   ```bash
   # Ensure Docker is running and buildx is available
   docker buildx version
   ```

4. **Node.js** >= 18
   ```bash
   brew install node
   ```

## Quick Start

### 1. Configure Variables

```bash
# Copy the example file
cp terraform.tfvars.example terraform.tfvars

# Edit with your values
nano terraform.tfvars
```

Fill in your AWS credentials for Bedrock access:
```hcl
aws_access_key_id     = "YOUR_ACCESS_KEY"
aws_secret_access_key = "YOUR_SECRET_KEY"
```

### 2. Deploy Everything

```bash
./deploy.sh
```

This single command will:
- Create all AWS infrastructure (S3, CloudFront, ECR, App Runner)
- Build and push the Docker image
- Build and deploy the React frontend
- Output the URLs for your app

### 3. Access Your App

After deployment completes:
- **Frontend**: `https://xxxxxxxxx.cloudfront.net`
- **API**: `https://xxxxxxxxx.us-east-1.awsapprunner.com`

## Individual Deployments

### Redeploy Backend Only
After making changes to the Django backend:
```bash
./deploy-backend.sh
```

### Redeploy Frontend Only
After making changes to the React frontend:
```bash
./deploy-frontend.sh
```

## Custom Domain Setup

After deployment, you'll get CNAME values. Add these DNS records:

| Type  | Name | Value |
|-------|------|-------|
| CNAME | app  | `xxxxxxxxx.cloudfront.net` |
| CNAME | api  | `xxxxxxxxx.us-east-1.awsapprunner.com` |

For SSL on custom domains, you'll need to:
1. Request an ACM certificate
2. Add it to CloudFront/App Runner
3. Update Terraform config

## Costs Estimate

| Service | Monthly Cost (Estimate) |
|---------|------------------------|
| App Runner | ~$5-15 (1 vCPU, 2GB) |
| CloudFront | ~$1-5 (depends on traffic) |
| S3 | < $1 |
| ECR | < $1 |
| **Total** | **~$7-20/month** |

## Destroy Resources

To tear down all resources:
```bash
./destroy.sh
```

⚠️ **Warning**: This permanently deletes everything!

## Troubleshooting

### Docker Build Fails
Ensure Docker Desktop is running and you have buildx:
```bash
docker buildx create --use
```

### App Runner Not Updating
Check the App Runner console for deployment status. You can force a new deployment:
```bash
aws apprunner start-deployment --service-arn <service-arn>
```

### CloudFront 403 Error
Wait 5-10 minutes for distribution to propagate, or invalidate cache:
```bash
aws cloudfront create-invalidation --distribution-id <id> --paths "/*"
```

## Files

```
terraform/
├── main.tf                 # Main Terraform configuration
├── terraform.tfvars.example # Example variables (copy to terraform.tfvars)
├── deploy.sh               # Full deployment script
├── deploy-backend.sh       # Backend-only deployment
├── deploy-frontend.sh      # Frontend-only deployment
├── destroy.sh              # Destroy all resources
└── README.md               # This file
```
