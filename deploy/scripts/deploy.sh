#!/bin/bash

set -e

APP_NAME="mcp-simple"
IMAGE_NAME="${APP_NAME}"
REGISTRY="docker.io"
TAG="${GIT_COMMIT:-latest}"

echo "=== Starting deployment process ==="

if [ -z "$1" ]; then
    echo "Usage: $0 <environment>"
    echo "Environments: dev, staging, production"
    exit 1
fi

ENV="$1"

echo "Environment: $ENV"

echo "=== Building Docker image ==="
docker build -f ../deploy/Dockerfile -t "${IMAGE_NAME}:${TAG}" ..

echo "=== Tagging image ==="
docker tag "${IMAGE_NAME}:${TAG}" "${REGISTRY}/${DOCKER_USERNAME}/${IMAGE_NAME}:${TAG}"
docker tag "${IMAGE_NAME}:${TAG}" "${REGISTRY}/${DOCKER_USERNAME}/${IMAGE_NAME}:${ENV}"

echo "=== Pushing to registry ==="
docker push "${REGISTRY}/${DOCKER_USERNAME}/${IMAGE_NAME}:${TAG}"
docker push "${REGISTRY}/${DOCKER_USERNAME}/${IMAGE_NAME}:${ENV}"

echo "=== Deploying to K3s ==="
kubectl apply -f ../deploy/k3s-deployment.yaml
kubectl set image deployment/${APP_NAME} ${APP_NAME}=${REGISTRY}/${DOCKER_USERNAME}/${IMAGE_NAME}:${TAG}
kubectl rollout status deployment/${APP_NAME}

echo "=== Deployment completed successfully ==="
