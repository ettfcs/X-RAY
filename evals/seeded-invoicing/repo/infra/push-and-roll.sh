#!/usr/bin/env bash
set -euo pipefail
IMAGE="$1"; ENVIRONMENT="$2"
REPO="123456789012.dkr.ecr.eu-central-1.amazonaws.com"
docker tag "$IMAGE" "$REPO/$IMAGE"
docker push "$REPO/$IMAGE"
aws ecs update-service --cluster "faturaci-$ENVIRONMENT" --service api --force-new-deployment
