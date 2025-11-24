"""
Configuration templates for Grafana.
"""

import logging
from oculus_operator.templates.base import ConfigTemplate
from oculus_operator.models import OculusSpec

logger = logging.getLogger(__name__)


class GrafanaConfig(ConfigTemplate):
    """Grafana main configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Grafana configuration."""
        # Grafana domain can be derived from namespace or use default
        domain = f"grafana.{namespace}.local"

        config = f"""[paths]
data = /var/lib/grafana/data
logs = /var/log/grafana
plugins = /var/lib/grafana/plugins
provisioning = /etc/grafana/provisioning

[server]
domain = {domain}
root_url = %(protocol)s://%(domain)s:%(http_port)s/
serve_from_sub_path = false

[database]
type = sqlite3
path = /var/lib/grafana/data/grafana.db

[session]
provider = memory

[analytics]
check_for_updates = true
reporting_enabled = false

[log]
mode = console
level = info

[security]
admin_user = admin
admin_password = admin  # Change this in production!
secret_key = CHANGE_THIS_SECRET_KEY

[users]
allow_sign_up = false

[auth.anonymous]
enabled = false

[datasources]
default = true
"""
        return self.substitute_namespace(config, namespace)


class GrafanaDatasourcesConfig(ConfigTemplate):
    """Grafana datasources configuration template."""

    def render(self, namespace: str, spec: OculusSpec) -> str:
        """Render Grafana datasources configuration."""
        config = """apiVersion: 1

datasources:
  - name: Mimir
    type: prometheus
    access: proxy
    url: http://mimir-query-frontend:8080
    isDefault: true
    jsonData:
      httpMethod: POST
      exemplarTraceIdDestinations:
        - name: traceID
          datasourceUid: tempo
          tags: []

  - name: Loki
    type: loki
    access: proxy
    url: http://loki-query-frontend:3100
    jsonData:
      maxLines: 1000

  - name: Tempo
    type: tempo
    access: proxy
    url: http://tempo-querier:3200
    uid: tempo
    jsonData:
      httpMethod: GET
      tracesToLogs:
        datasourceUid: loki
        tags: ['job', 'instance', 'pod', 'namespace']
        mappedTags: [{ key: 'service.name', value: 'service' }]
        mapTagNamesEnabled: false
        spanStartTimeShift: '1h'
        spanEndTimeShift: '1h'
        filterByTraceID: false
        filterBySpanID: false
      tracesToMetrics:
        datasourceUid: mimir
        tags: [{ key: 'service.name', value: 'service' }, { key: 'job' }]
        queries:
          - name: 'Sample query'
            query: 'sum(rate(tempo_spanmetrics_latency_bucket{$$__tags}[5m]))'
      nodeGraph:
        enabled: true
      search:
        hide: false
      serviceMap:
        datasourceUid: mimir
      spanBar:
        type: 'Tag'
        tag: 'http.path'
"""
        return self.substitute_namespace(config, namespace)

