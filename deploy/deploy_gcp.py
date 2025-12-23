#!/usr/bin/env python3
"""
RSA Cryptosystem - GCP Cloud Run Deployment Script
Deploy the containerized app to Google Cloud Run at a moment's notice.

Usage:
    python deploy_gcp.py launch    # Deploy to Cloud Run (get a public URL)
    python deploy_gcp.py status    # Check status of deployed service
    python deploy_gcp.py url       # Get the public URL of the service
    python deploy_gcp.py delete    # Delete the Cloud Run service
    python deploy_gcp.py logs      # View recent logs
"""

import subprocess
import sys
import os
import json
from pathlib import Path

# Load environment variables
def load_env():
    env_file = Path(__file__).parent.parent / '.env'  # Project root
    if env_file.exists():
        with open(env_file) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ.setdefault(key, value)

load_env()

# GCP Configuration
PROJECT_ID = os.getenv('GCP_PROJECT_ID', 'llmproject-456318')
REGION = os.getenv('GCP_REGION', 'us-central1')
SERVICE_NAME = os.getenv('CLOUD_RUN_SERVICE', 'rsa-cryptosystem')
IMAGE_TAG = os.getenv('IMAGE_TAG', 'latest')
CREDENTIALS_FILE = os.getenv('GCP_CREDENTIALS_FILE', 'gcp-credentials.json')

# Artifact Registry config
AR_LOCATION = os.getenv('ARTIFACT_REGISTRY_LOCATION', 'us-central1')
AR_REPO = os.getenv('ARTIFACT_REGISTRY_REPO', 'rsa-crypto')

def run_cmd(cmd, capture=True, check=True):
    """Run a shell command"""
    print(f"Running: {cmd}")
    result = subprocess.run(
        cmd,
        shell=True,
        capture_output=capture,
        text=True,
        check=False
    )
    if check and result.returncode != 0:
        print(f"Error: {result.stderr}")
        return None
    return result

def authenticate():
    """Authenticate with GCP using service account"""
    creds_path = Path(__file__).parent / CREDENTIALS_FILE
    if not creds_path.exists():
        print(f"Error: Credentials file not found: {creds_path}")
        return False

    result = run_cmd(f'gcloud auth activate-service-account --key-file="{creds_path}" --project={PROJECT_ID}')
    if result and result.returncode == 0:
        print("Authenticated with GCP")
        return True
    return False

def create_artifact_registry():
    """Create Artifact Registry repository if it doesn't exist"""
    print(f"Checking Artifact Registry repository '{AR_REPO}'...")

    # Check if repo exists
    result = run_cmd(
        f'gcloud artifacts repositories describe {AR_REPO} --location={AR_LOCATION} --project={PROJECT_ID}',
        check=False
    )

    if result and result.returncode == 0:
        print(f"Repository '{AR_REPO}' already exists")
        return True

    # Create repo
    print(f"Creating Artifact Registry repository '{AR_REPO}'...")
    result = run_cmd(
        f'gcloud artifacts repositories create {AR_REPO} '
        f'--repository-format=docker '
        f'--location={AR_LOCATION} '
        f'--project={PROJECT_ID} '
        f'--description="RSA Cryptosystem Docker images"'
    )

    return result and result.returncode == 0

def configure_docker_auth():
    """Configure Docker to authenticate with Artifact Registry"""
    print("Configuring Docker authentication for Artifact Registry...")
    result = run_cmd(f'gcloud auth configure-docker {AR_LOCATION}-docker.pkg.dev --quiet')
    return result and result.returncode == 0

def get_image_uri():
    """Get the full image URI for Artifact Registry"""
    return f"{AR_LOCATION}-docker.pkg.dev/{PROJECT_ID}/{AR_REPO}/{SERVICE_NAME}:{IMAGE_TAG}"

def build_and_push_image():
    """Build Docker image and push to Artifact Registry"""
    image_uri = get_image_uri()

    print("Building Docker image...")
    result = run_cmd(f'docker build -t {SERVICE_NAME}:{IMAGE_TAG} .')
    if not result or result.returncode != 0:
        print("Docker build failed")
        return False

    print(f"Tagging image for Artifact Registry: {image_uri}")
    result = run_cmd(f'docker tag {SERVICE_NAME}:{IMAGE_TAG} {image_uri}')
    if not result or result.returncode != 0:
        print("Docker tag failed")
        return False

    print("Pushing image to Artifact Registry...")
    result = run_cmd(f'docker push {image_uri}')
    if not result or result.returncode != 0:
        print("Docker push failed")
        return False

    print(f"Image pushed: {image_uri}")
    return True

def deploy_to_cloud_run():
    """Deploy the container to Cloud Run"""
    image_uri = get_image_uri()

    print(f"Deploying to Cloud Run service '{SERVICE_NAME}'...")

    result = run_cmd(
        f'gcloud run deploy {SERVICE_NAME} '
        f'--image={image_uri} '
        f'--platform=managed '
        f'--region={REGION} '
        f'--project={PROJECT_ID} '
        f'--allow-unauthenticated '
        f'--port=80 '
        f'--memory=512Mi '
        f'--cpu=1 '
        f'--min-instances=0 '
        f'--max-instances=2 '
        f'--timeout=300'
    )

    if not result or result.returncode != 0:
        print("Cloud Run deployment failed")
        return None

    # Get the service URL
    url_result = run_cmd(
        f'gcloud run services describe {SERVICE_NAME} '
        f'--platform=managed '
        f'--region={REGION} '
        f'--project={PROJECT_ID} '
        f'--format="value(status.url)"'
    )

    if url_result and url_result.returncode == 0:
        return url_result.stdout.strip()
    return None

def launch():
    """Full deployment pipeline"""
    print("\n" + "="*60)
    print("RSA CRYPTOSYSTEM - GCP CLOUD RUN DEPLOYMENT")
    print("="*60 + "\n")

    # Step 1: Authenticate
    if not authenticate():
        print("Authentication failed")
        return

    # Step 2: Create Artifact Registry
    if not create_artifact_registry():
        print("Failed to create Artifact Registry")
        return

    # Step 3: Configure Docker auth
    if not configure_docker_auth():
        print("Failed to configure Docker authentication")
        return

    # Step 4: Build and push image
    if not build_and_push_image():
        print("Failed to build/push image")
        return

    # Step 5: Deploy to Cloud Run
    url = deploy_to_cloud_run()

    if url:
        print("\n" + "="*60)
        print("DEPLOYMENT SUCCESSFUL!")
        print("="*60)
        print(f"\nYour RSA Cryptosystem is live at:")
        print(f"\n   {url}")
        print(f"\nShare this URL with anyone to access the app!")
        print("="*60 + "\n")
    else:
        print("\nDeployment failed. Check the logs above for details.")

def get_status():
    """Get status of the Cloud Run service"""
    authenticate()

    result = run_cmd(
        f'gcloud run services describe {SERVICE_NAME} '
        f'--platform=managed '
        f'--region={REGION} '
        f'--project={PROJECT_ID} '
        f'--format="table(status.conditions.type,status.conditions.status,status.conditions.message)"',
        check=False
    )

    if result and result.returncode == 0:
        print("\n" + "="*60)
        print(f"SERVICE STATUS: {SERVICE_NAME}")
        print("="*60)
        print(result.stdout)

        # Get URL
        url_result = run_cmd(
            f'gcloud run services describe {SERVICE_NAME} '
            f'--platform=managed '
            f'--region={REGION} '
            f'--project={PROJECT_ID} '
            f'--format="value(status.url)"',
            check=False
        )
        if url_result and url_result.stdout.strip():
            print(f"\nService URL: {url_result.stdout.strip()}")
    else:
        print(f"Service '{SERVICE_NAME}' not found or not deployed yet.")

def get_url():
    """Get just the URL of the deployed service"""
    authenticate()

    result = run_cmd(
        f'gcloud run services describe {SERVICE_NAME} '
        f'--platform=managed '
        f'--region={REGION} '
        f'--project={PROJECT_ID} '
        f'--format="value(status.url)"',
        check=False
    )

    if result and result.returncode == 0 and result.stdout.strip():
        url = result.stdout.strip()
        print(url)
        return url
    else:
        print("Service not deployed or URL not available")
        return None

def delete_service():
    """Delete the Cloud Run service"""
    authenticate()

    print(f"Deleting Cloud Run service '{SERVICE_NAME}'...")
    result = run_cmd(
        f'gcloud run services delete {SERVICE_NAME} '
        f'--platform=managed '
        f'--region={REGION} '
        f'--project={PROJECT_ID} '
        f'--quiet'
    )

    if result and result.returncode == 0:
        print("Service deleted successfully")
    else:
        print("Failed to delete service")

def view_logs():
    """View recent logs from the Cloud Run service"""
    authenticate()

    print(f"Fetching logs for '{SERVICE_NAME}'...")
    result = run_cmd(
        f'gcloud logging read '
        f'"resource.type=cloud_run_revision AND resource.labels.service_name={SERVICE_NAME}" '
        f'--project={PROJECT_ID} '
        f'--limit=50 '
        f'--format="table(timestamp,severity,textPayload)"',
        check=False
    )

    if result:
        print(result.stdout if result.stdout else "No logs found")

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return

    command = sys.argv[1].lower()

    # Change to script directory
    os.chdir(Path(__file__).parent)

    if command == 'launch':
        launch()
    elif command == 'status':
        get_status()
    elif command == 'url':
        get_url()
    elif command == 'delete':
        delete_service()
    elif command == 'logs':
        view_logs()
    else:
        print(f"Unknown command: {command}")
        print(__doc__)

if __name__ == '__main__':
    main()
