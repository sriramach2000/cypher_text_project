#!/bin/bash
# Quick deployment script for RSA Cryptosystem
# Usage: ./deploy/deploy.sh [launch|status|url|delete|local]

set -e

# Go to project root (parent of deploy/)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_ROOT"

# Load environment variables
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

print_banner() {
    echo -e "${CYAN}"
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║       RSA CRYPTOSYSTEM - GCP CLOUD RUN DEPLOYMENT        ║"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo -e "${NC}"
}

check_dependencies() {
    echo "Checking dependencies..."
    command -v docker &> /dev/null || { echo -e "${RED}Error: Docker not installed${NC}"; exit 1; }
    command -v gcloud &> /dev/null || { echo -e "${RED}Error: gcloud not installed${NC}"; exit 1; }
    echo -e "${GREEN}All dependencies OK${NC}"
}

launch() {
    print_banner
    check_dependencies
    echo -e "${YELLOW}Deploying to Google Cloud Run...${NC}"
    python3 deploy/deploy_gcp.py launch
}

status() { python3 deploy/deploy_gcp.py status; }
get_url() { python3 deploy/deploy_gcp.py url; }
delete() { echo -e "${RED}Deleting service...${NC}"; python3 deploy/deploy_gcp.py delete; }
logs() { python3 deploy/deploy_gcp.py logs; }

local_test() {
    print_banner
    echo -e "${YELLOW}Building and running locally...${NC}"
    docker-compose up --build -d
    echo -e "${GREEN}Local: http://localhost:8080${NC}"
}

case "${1:-help}" in
    launch) launch ;;
    status) status ;;
    url) get_url ;;
    delete) delete ;;
    logs) logs ;;
    local) local_test ;;
    *)
        echo "Usage: $0 [launch|status|url|delete|logs|local]"
        echo ""
        echo "  launch  - Deploy to GCP Cloud Run"
        echo "  status  - Check deployment status"
        echo "  url     - Get public URL"
        echo "  delete  - Remove deployment"
        echo "  local   - Run locally with Docker"
        ;;
esac
