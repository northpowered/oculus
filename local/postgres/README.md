# PostgreSQL + pgAdmin Development Environment

This directory contains scripts and manifests to deploy PostgreSQL 16 and pgAdmin for local development purposes.

## Prerequisites

- Kubernetes cluster (e.g., k3d, minikube, kind)
- `kubectl` configured to access your cluster
- Traefik ingress controller installed
- `local-path` StorageClass available (typically default in k3d/k3s)

## Quick Start

### Deploy

```bash
cd local/postgres
./deploy.sh
```

This will:
- Create a `dev-postgres` namespace
- Deploy PostgreSQL 16 StatefulSet with persistence using `local-path` StorageClass
- Deploy pgAdmin with web UI
- Configure ingress for pgAdmin at `http://pgadmin.localhost`
- Pre-configure pgAdmin with the PostgreSQL connection

### Undeploy

```bash
./undeploy.sh
```

This will remove all resources and optionally delete the namespace and persistent volumes.

## Access Details

### pgAdmin Web UI

- **URL**: http://pgadmin.localhost
- **Email**: admin@admin.com
- **Password**: password

The PostgreSQL server is pre-configured in pgAdmin as "PostgreSQL Dev" with saved credentials.

### PostgreSQL Database

#### From within the cluster:

```yaml
host: postgresql.dev-postgres.svc.cluster.local
port: 5432
database: postgres  # or defaultdb
username: admin
password: password
```

#### From your local machine:

```bash
# Port forward
kubectl port-forward -n dev-postgres svc/postgresql 5432:5432

# Connect with psql
psql -h localhost -p 5432 -U admin -d postgres
# Password: password
```

#### Using postgres superuser:

```yaml
username: postgres
password: password
```

## Configuration

### PostgreSQL

- **Version**: PostgreSQL 16 (official Docker image)
- **Persistence**: 5Gi PVC using `local-path` StorageClass
- **Default Database**: postgres (standard) + defaultdb (created on init)
- **Admin User**: admin / password (superuser)
- **Superuser**: postgres / password
- **Deployment**: StatefulSet with health checks

### pgAdmin

- **Version**: Latest (dpage/pgadmin4)
- **Persistence**: 2Gi PVC using `local-path` StorageClass
- **Ingress**: Enabled for `pgadmin.localhost` (Traefik)
- **Server Definitions**: Pre-configured with PostgreSQL connection and saved passwords
- **Deployment**: Standard Deployment with health checks

## Architecture

The setup uses raw Kubernetes manifests for full control and transparency:

- `postgres.yaml` - PostgreSQL StatefulSet, Service, PVC, ConfigMap for init scripts
- `pgadmin.yaml` - pgAdmin Deployment, Service, Ingress, PVC, ConfigMap for server config
- `deploy.sh` - Deployment script
- `undeploy.sh` - Cleanup script

## Useful Commands

### Check deployment status

```bash
kubectl get all -n dev-postgres
```

### View logs

```bash
# PostgreSQL logs
kubectl logs -n dev-postgres -l app=postgresql -f

# pgAdmin logs
kubectl logs -n dev-postgres -l app=pgadmin -f
```

### Access PostgreSQL shell

```bash
kubectl exec -it -n dev-postgres postgresql-0 -- psql -U admin -d postgres
```

### List databases

```bash
kubectl exec -it -n dev-postgres postgresql-0 -- psql -U postgres -c "\l"
```

### Create a new database

```bash
kubectl exec -it -n dev-postgres postgresql-0 -- \
  psql -U postgres -c "CREATE DATABASE myapp;"
```

### Test connectivity

```bash
kubectl exec -it -n dev-postgres postgresql-0 -- pg_isready -U postgres
```

## Troubleshooting

### pgAdmin can't connect to PostgreSQL

1. Check if PostgreSQL is running:
   ```bash
   kubectl get pods -n dev-postgres
   ```

2. Verify the service exists:
   ```bash
   kubectl get svc -n dev-postgres
   ```

3. Check PostgreSQL logs:
   ```bash
   kubectl logs -n dev-postgres postgresql-0
   ```

4. Test connection from pgAdmin pod:
   ```bash
   kubectl exec -n dev-postgres deployment/pgadmin -- \
     nc -zv postgresql.dev-postgres.svc.cluster.local 5432
   ```

### Ingress not working

1. Verify Traefik is running:
   ```bash
   kubectl get pods -n kube-system -l app.kubernetes.io/name=traefik
   ```

2. Check ingress status:
   ```bash
   kubectl get ingress -n dev-postgres
   kubectl describe ingress -n dev-postgres pgadmin
   ```

3. Verify `/etc/hosts` or DNS resolution for `pgadmin.localhost`

### Persistence issues

1. Check PVCs:
   ```bash
   kubectl get pvc -n dev-postgres
   ```

2. Verify `local-path` StorageClass:
   ```bash
   kubectl get storageclass local-path
   ```

3. Check PV bindings:
   ```bash
   kubectl get pv
   ```

### PostgreSQL won't start

1. Check pod events:
   ```bash
   kubectl describe pod -n dev-postgres postgresql-0
   ```

2. Check for permission issues in logs:
   ```bash
   kubectl logs -n dev-postgres postgresql-0
   ```

3. Verify PGDATA volume mount:
   ```bash
   kubectl exec -n dev-postgres postgresql-0 -- ls -la /var/lib/postgresql/data
   ```

## Customization

To customize the deployment, edit the YAML files:

### PostgreSQL (`postgres.yaml`)

- Change passwords: Edit the `postgres-secret` Secret
- Adjust storage size: Modify `postgres-pvc` PersistentVolumeClaim
- Change resource limits: Edit the `resources` section in StatefulSet
- Add init scripts: Add SQL to the `postgres-init` ConfigMap

### pgAdmin (`pgadmin.yaml`)

- Change credentials: Edit the `pgadmin-secret` Secret
- Modify ingress host: Change `host` in the Ingress resource
- Adjust storage size: Modify `pgadmin-pvc` PersistentVolumeClaim
- Add more servers: Edit the `pgadmin-config` ConfigMap

## Notes

- This setup is intended for **local development only**
- Default credentials are used for simplicity - **DO NOT use in production**
- Data persists across pod restarts via PersistentVolumes
- To completely remove data, delete the namespace with PVCs
- pgAdmin passwords are pre-configured in the pgpass file for convenience
- The setup uses official PostgreSQL and pgAdmin Docker images

