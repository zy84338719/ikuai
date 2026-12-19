COMPOSE ?= docker compose
KUBECTL ?= kubectl
KUSTOMIZE_DIR := deploy/k8s

.PHONY: help up up-with-agent down logs ps build-images build-all k8s-apply k8s-delete k8s-agent-apply k8s-agent-delete clean

help:
	@echo "Available targets:"
	@echo "  make up               - Start central ikuai-tools-service + ikuai-frontend via Docker Compose"
	@echo "  make up-with-agent    - Start central stack plus local ikuai-agent sidecar"
	@echo "  make down             - Stop central stack"
	@echo "  make logs             - Tail logs of central stack"
	@echo "  make ps               - Show running containers"
	@echo "  make build-images     - Build Docker images for all 3 business repos"
	@echo "  make build-all        - Build Go binaries (amd64/arm64), web dist, and optionally Docker images"
	@echo "  make k8s-apply        - Apply Kubernetes central manifests via Kustomize (deploy/k8s)"
	@echo "  make k8s-delete       - Delete Kubernetes central manifests"
	@echo "  make k8s-agent-apply  - Deploy optional branch ikuai-agent example Deployment"
	@echo "  make clean            - Clean local bin/ build output"

up:
	@test -f .env || cp .env.example .env
	$(COMPOSE) up -d

up-with-agent:
	@test -f .env || cp .env.example .env
	$(COMPOSE) --profile with-agent up -d

down:
	$(COMPOSE) --profile with-agent down

logs:
	$(COMPOSE) logs -f --tail=200

ps:
	$(COMPOSE) ps

build-images:
	docker build -f ../ikuai-tools-service/Dockerfile -t ikuai-tools-service:latest ..
	docker build -f ../ikuai-agent/Dockerfile -t ikuai-agent:latest ../ikuai-agent
	docker build -t ikuai-frontend:latest ../ikuai-frontend

build-all:
	./scripts/build-all.sh

k8s-apply:
	$(KUBECTL) apply -k $(KUSTOMIZE_DIR)

k8s-delete:
	$(KUBECTL) delete -k $(KUSTOMIZE_DIR)

k8s-agent-apply:
	$(KUBECTL) apply -f $(KUSTOMIZE_DIR)/agent-example.yaml

k8s-agent-delete:
	$(KUBECTL) delete -f $(KUSTOMIZE_DIR)/agent-example.yaml --ignore-not-found

clean:
	rm -rf bin/
