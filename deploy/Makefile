.PHONY: help build build-no-cache run stop clean logs push deploy-k3s

APP_NAME := mcp-simple
IMAGE_NAME := $(APP_NAME)
REGISTRY := docker.io
TAG := latest

help:
	@echo "Usage: make [target]"
	@echo ""
	@echo "Targets:"
	@echo "  build          Build Docker image"
	@echo "  build-no-cache Build Docker image without cache"
	@echo "  run            Run container in foreground"
	@echo "  run-detached   Run container in background"
	@echo "  stop           Stop running container"
	@echo "  clean          Remove container and image"
	@echo "  logs           View container logs"
	@echo "  push           Push image to registry"
	@echo "  deploy-k3s     Deploy to K3s cluster"
	@echo "  undeploy-k3s   Remove from K3s cluster"

build:
	docker build -f Dockerfile -t $(IMAGE_NAME):$(TAG) ..

build-no-cache:
	docker build --no-cache -f Dockerfile -t $(IMAGE_NAME):$(TAG) ..

run:
	docker run --rm -p 8000:8000 --env-file ../.env $(IMAGE_NAME):$(TAG)

run-detached:
	docker run -d -p 8000:8000 --env-file ../.env --name $(APP_NAME) $(IMAGE_NAME):$(TAG)

stop:
	docker stop $(APP_NAME)

clean:
	docker rm -f $(APP_NAME) || true
	docker rmi -f $(IMAGE_NAME):$(TAG) || true

logs:
	docker logs -f $(APP_NAME)

push:
	docker tag $(IMAGE_NAME):$(TAG) $(REGISTRY)/$(USER)/$(IMAGE_NAME):$(TAG)
	docker push $(REGISTRY)/$(USER)/$(IMAGE_NAME):$(TAG)

deploy-k3s:
	kubectl apply -f k3s-secrets.yaml
	kubectl apply -f k3s-deployment.yaml

undeploy-k3s:
	kubectl delete -f k3s-deployment.yaml
	kubectl delete -f k3s-secrets.yaml
