# GitHub Actions Workflows

This directory contains CI/CD workflows for the Oculus project.

## Operator Build Workflow

The `operator-build.yml` workflow automatically builds and pushes the operator Docker image to GitHub Container Registry (GHCR).

### Features

- **Automated Testing**: Runs tests before building the image
- **Docker Build**: Builds the operator container image with caching
- **Image Publishing**: Pushes to `ghcr.io/<owner>/<repo>/oculus-operator`
- **Smart Tagging**: Automatically tags images with:
  - `latest` (on main branch)
  - Branch name (for feature branches)
  - Commit SHA
  - Semantic version tags (if version is detected)
  - Custom tags (via workflow_dispatch)

### Triggers

The workflow runs on:
- **Push to main**: Builds and pushes the image
- **Push to release branches**: Builds and pushes with branch tag
- **Pull Requests**: Builds only (does not push) to verify the image builds
- **Manual dispatch**: Allows manual triggering with optional custom tag

### Usage

#### Automatic (on push to main)
```bash
git push origin main
# Workflow automatically runs and pushes image
```

#### Manual trigger
1. Go to Actions tab in GitHub
2. Select "Build and Push Operator"
3. Click "Run workflow"
4. Optionally provide a custom tag
5. Click "Run workflow"

#### Pulling the image
```bash
# Login to GHCR (if not already logged in)
echo $GITHUB_TOKEN | docker login ghcr.io -u USERNAME --password-stdin

# Pull the image
docker pull ghcr.io/<owner>/<repo>/oculus-operator:latest
```

### Image Location

Images are published to:
```
ghcr.io/<owner>/<repo>/oculus-operator:<tag>
```

For example:
- `ghcr.io/myorg/oculus/oculus-operator:latest`
- `ghcr.io/myorg/oculus/oculus-operator:main-abc1234`
- `ghcr.io/myorg/oculus/oculus-operator:v1.0.0`

### Permissions

The workflow requires:
- `contents: read` - To checkout the repository
- `packages: write` - To push images to GHCR

These permissions are automatically granted via `GITHUB_TOKEN`.

### Caching

The workflow uses:
- **Docker layer caching**: Via GitHub Actions cache (GHA cache)
- **Poetry dependencies**: Cached virtual environment for faster test runs

### Configuration

To customize the workflow, edit `.github/workflows/operator-build.yml`:

- Change image name: Modify `IMAGE_NAME` in `env` section
- Change registry: Modify `REGISTRY` in `env` section
- Adjust tags: Modify the `tags` section in the metadata extraction step
- Add build args: Add to the `build-args` section

### Troubleshooting

#### Image not found
- Ensure the workflow completed successfully
- Check that you're using the correct repository path
- Verify you're logged into GHCR: `docker login ghcr.io`

#### Permission denied
- Ensure the repository has packages write permission enabled
- Check that `GITHUB_TOKEN` has the required permissions

#### Tests failing
- Check the test job logs in the Actions tab
- Ensure all dependencies are properly specified in `pyproject.toml`

