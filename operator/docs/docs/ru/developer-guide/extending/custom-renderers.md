# Пользовательские рендереры

Руководство по реализации пользовательских рендереров для преобразований ресурсов на основе шаблонов.

## Обзор

Рендереры применяют шаблоны и преобразования к сгенерированным ресурсам. Они позволяют динамически внедрять конфигурацию, генерировать ресурсы на основе шаблонов и выполнять сложные манипуляции с ресурсами.

---

## Архитектура рендереров

### BaseRenderer

```python
from abc import ABC, abstractmethod
from typing import Dict, Any

class BaseRenderer(ABC):
    """Abstract base class for component renderers."""
    
    @abstractmethod
    def render(self, resources: Dict[str, Any]) -> Dict[str, Any]:
        """Apply rendering logic to resources."""
        pass
    
    def apply_template(self, template: str, context: Dict) -> str:
        """Apply template with context."""
        pass
    
    def transform_resource(self, resource: Dict[str, Any]) -> Dict[str, Any]:
        """Transform a single resource."""
        pass
```

---

## Создание пользовательского рендерера

### Шаг 1: Определение класса рендерера

```python
from typing import Dict, Any
from oculus_operator.renderers.base import BaseRenderer

class CustomRenderer(BaseRenderer):
    """Custom renderer for component resources."""
    
    def __init__(self, namespace: str, config: Dict[str, Any]):
        self.namespace = namespace
        self.config = config
    
    def render(self, resources: Dict[str, Any]) -> Dict[str, Any]:
        """Render all resources with custom logic."""
        rendered = {}
        
        for resource_type, resource in resources.items():
            if resource:
                rendered[resource_type] = self.transform_resource(resource)
        
        return rendered
    
    def transform_resource(self, resource: Dict[str, Any]) -> Dict[str, Any]:
        """Transform a single resource."""
        # Применение преобразований
        resource = self._inject_labels(resource)
        resource = self._inject_annotations(resource)
        resource = self._apply_security_context(resource)
        
        return resource
    
    def _inject_labels(self, resource: Dict[str, Any]) -> Dict[str, Any]:
        """Inject standard labels."""
        if 'metadata' not in resource:
            resource['metadata'] = {}
        if 'labels' not in resource['metadata']:
            resource['metadata']['labels'] = {}
        
        resource['metadata']['labels'].update({
            'oculus.io/managed': 'true',
            'oculus.io/namespace': self.namespace,
        })
        
        return resource
```

---

## Паттерны рендереров

### Паттерн 1: Рендеринг на основе шаблонов

Использование шаблонов для генерации конфигурации:

```python
from jinja2 import Template

class TemplateRenderer(BaseRenderer):
    """Renderer using Jinja2 templates."""
    
    def __init__(self, template_dir: str):
        self.template_dir = template_dir
    
    def render_config(self, template_name: str, context: Dict) -> str:
        """Render configuration from template."""
        
        template_path = f'{self.template_dir}/{template_name}.j2'
        with open(template_path) as f:
            template = Template(f.read())
        
        return template.render(**context)
    
    def render(self, resources: Dict[str, Any]) -> Dict[str, Any]:
        """Render all resources using templates."""
        
        context = self._build_context()
        
        for resource_type, resource in resources.items():
            if resource_type == 'configmap':
                # Рендеринг конфигурации из шаблона
                config_content = self.render_config(
                    'component_config',
                    context
                )
                resource['data']['config.yaml'] = config_content
        
        return resources
```

**Пример шаблона** (`component_config.j2`):

```yaml
# Component configuration
server:
  http_listen_port: {{ http_port }}
  grpc_listen_port: {{ grpc_port }}

storage:
  type: {{ storage_type }}
  backend: {{ storage_backend }}
  
{% if s3_config %}
s3:
  endpoint: {{ s3_config.endpoint }}
  bucket: {{ s3_config.bucket }}
  region: {{ s3_config.region }}
{% endif %}

limits:
  max_series: {{ limits.max_series }}
  ingestion_rate: {{ limits.ingestion_rate }}
```

### Паттерн 2: Условная модификация ресурсов

```python
class ConditionalRenderer(BaseRenderer):
    """Apply conditional modifications to resources."""
    
    def transform_resource(self, resource: Dict[str, Any]) -> Dict[str, Any]:
        """Conditionally modify resource."""
        
        # Добавить init container, если включено хранилище
        if self.storage_enabled and resource['kind'] == 'Deployment':
            resource = self._add_init_container(resource)
        
        # Добавить sidecar, если включён мониторинг
        if self.monitoring_enabled and resource['kind'] == 'Deployment':
            resource = self._add_monitoring_sidecar(resource)
        
        # Добавить network policies, если включена безопасность
        if self.security_enabled:
            resource = self._add_security_context(resource)
        
        return resource
    
    def _add_init_container(self, deployment: Dict) -> Dict:
        """Add init container to deployment."""
        if 'initContainers' not in deployment['spec']['template']['spec']:
            deployment['spec']['template']['spec']['initContainers'] = []
        
        deployment['spec']['template']['spec']['initContainers'].append({
            'name': 'init-storage',
            'image': 'busybox:latest',
            'command': ['sh', '-c', 'mkdir -p /data && chown 1000:1000 /data'],
            'volumeMounts': [{
                'name': 'data',
                'mountPath': '/data',
            }],
        })
        
        return deployment
```

### Паттерн 3: Многостадийный рендеринг

Применение преобразований в несколько стадий:

```python
class MultiStageRenderer(BaseRenderer):
    """Apply rendering in multiple stages."""
    
    def render(self, resources: Dict[str, Any]) -> Dict[str, Any]:
        """Render resources in stages."""
        
        # Стадия 1: Базовые преобразования
        resources = self._stage1_basic_transforms(resources)
        
        # Стадия 2: Применение шаблонов
        resources = self._stage2_apply_templates(resources)
        
        # Стадия 3: Финальные корректировки
        resources = self._stage3_final_adjustments(resources)
        
        return resources
    
    def _stage1_basic_transforms(self, resources: Dict) -> Dict:
        """Stage 1: Apply basic transformations."""
        for resource_type, resource in resources.items():
            resource = self._inject_labels(resource)
            resource = self._inject_annotations(resource)
        return resources
    
    def _stage2_apply_templates(self, resources: Dict) -> Dict:
        """Stage 2: Apply templates."""
        for resource_type, resource in resources.items():
            if resource_type == 'configmap':
                resource['data'] = self._render_templates(resource['data'])
        return resources
    
    def _stage3_final_adjustments(self, resources: Dict) -> Dict:
        """Stage 3: Final adjustments."""
        for resource_type, resource in resources.items():
            resource = self._optimize_resource(resource)
        return resources
```

---

## Продвинутые техники рендеринга

### Динамические переменные окружения

```python
def _build_env_vars(self, base_env: list) -> list:
    """Build environment variables dynamically."""
    
    env_vars = base_env.copy()
    
    # Добавить namespace
    env_vars.append({
        'name': 'NAMESPACE',
        'valueFrom': {
            'fieldRef': {
                'fieldPath': 'metadata.namespace',
            },
        },
    })
    
    # Добавить имя пода
    env_vars.append({
        'name': 'POD_NAME',
        'valueFrom': {
            'fieldRef': {
                'fieldPath': 'metadata.name',
            },
        },
    })
    
    # Добавить из ConfigMap
    env_vars.append({
        'name': 'CONFIG_VALUE',
        'valueFrom': {
            'configMapKeyRef': {
                'name': 'config',
                'key': 'value',
            },
        },
    })
    
    # Добавить из Secret
    env_vars.append({
        'name': 'SECRET_VALUE',
        'valueFrom': {
            'secretKeyRef': {
                'name': 'secrets',
                'key': 'password',
            },
        },
    })
    
    return env_vars
```

### Внедрение Security Context

```python
def _apply_security_context(self, deployment: Dict) -> Dict:
    """Apply security context to deployment."""
    
    # Pod security context
    pod_spec = deployment['spec']['template']['spec']
    pod_spec['securityContext'] = {
        'runAsNonRoot': True,
        'runAsUser': 1000,
        'runAsGroup': 1000,
        'fsGroup': 1000,
        'seccompProfile': {
            'type': 'RuntimeDefault',
        },
    }
    
    # Container security context
    for container in pod_spec['containers']:
        container['securityContext'] = {
            'allowPrivilegeEscalation': False,
            'readOnlyRootFilesystem': True,
            'capabilities': {
                'drop': ['ALL'],
            },
        }
    
    return deployment
```

### Оптимизация ресурсов

```python
def _optimize_resource(self, resource: Dict[str, Any]) -> Dict[str, Any]:
    """Optimize resource definition."""
    
    if resource['kind'] == 'Deployment':
        # Добавить стратегию развёртывания
        resource['spec']['strategy'] = {
            'type': 'RollingUpdate',
            'rollingUpdate': {
                'maxSurge': 1,
                'maxUnavailable': 0,
            },
        }
        
        # Добавить pod disruption budget tolerations
        pod_spec = resource['spec']['template']['spec']
        pod_spec.setdefault('affinity', {})
        pod_spec['affinity']['podAntiAffinity'] = {
            'preferredDuringSchedulingIgnoredDuringExecution': [{
                'weight': 100,
                'podAffinityTerm': {
                    'labelSelector': {
                        'matchLabels': resource['spec']['selector']['matchLabels'],
                    },
                    'topologyKey': 'kubernetes.io/hostname',
                },
            }],
        }
    
    return resource
```

---

## Реальный пример: Рендерер Grafana

**Файл**: `operator/oculus_operator/renderers/grafana_renderer.py`

```python
from typing import Dict, Any
from .base import BaseRenderer
import yaml

class GrafanaRenderer(BaseRenderer):
    """Renderer for Grafana resources with datasource provisioning."""
    
    def __init__(
        self,
        namespace: str,
        mimir_endpoint: str,
        loki_endpoint: str,
        tempo_endpoint: str,
    ):
        self.namespace = namespace
        self.mimir_endpoint = mimir_endpoint
        self.loki_endpoint = loki_endpoint
        self.tempo_endpoint = tempo_endpoint
    
    def render(self, resources: Dict[str, Any]) -> Dict[str, Any]:
        """Render Grafana resources with datasources."""
        
        # Рендеринг ConfigMap источников данных
        if 'configmap' in resources:
            resources['datasources_configmap'] = self._render_datasources()
        
        # Обновление deployment с volume источников данных
        if 'deployment' in resources:
            resources['deployment'] = self._add_datasources_volume(
                resources['deployment']
            )
        
        # Конфигурация Grafana для subpath при необходимости
        if 'deployment' in resources and self.path_prefix:
            resources['deployment'] = self._configure_subpath(
                resources['deployment']
            )
        
        return resources
    
    def _render_datasources(self) -> Dict[str, Any]:
        """Generate datasources ConfigMap."""
        
        datasources = {
            'apiVersion': 1,
            'datasources': [
                {
                    'name': 'Mimir',
                    'type': 'prometheus',
                    'access': 'proxy',
                    'url': self.mimir_endpoint,
                    'isDefault': True,
                },
                {
                    'name': 'Loki',
                    'type': 'loki',
                    'access': 'proxy',
                    'url': self.loki_endpoint,
                },
                {
                    'name': 'Tempo',
                    'type': 'tempo',
                    'access': 'proxy',
                    'url': self.tempo_endpoint,
                },
            ],
        }
        
        return {
            'apiVersion': 'v1',
            'kind': 'ConfigMap',
            'metadata': {
                'name': 'grafana-datasources',
                'namespace': self.namespace,
            },
            'data': {
                'datasources.yaml': yaml.dump(datasources),
            },
        }
    
    def _add_datasources_volume(self, deployment: Dict) -> Dict:
        """Add datasources volume to deployment."""
        
        pod_spec = deployment['spec']['template']['spec']
        
        # Добавить volume
        if 'volumes' not in pod_spec:
            pod_spec['volumes'] = []
        pod_spec['volumes'].append({
            'name': 'datasources',
            'configMap': {
                'name': 'grafana-datasources',
            },
        })
        
        # Добавить volume mount
        container = pod_spec['containers'][0]
        if 'volumeMounts' not in container:
            container['volumeMounts'] = []
        container['volumeMounts'].append({
            'name': 'datasources',
            'mountPath': '/etc/grafana/provisioning/datasources',
        })
        
        return deployment
    
    def _configure_subpath(self, deployment: Dict) -> Dict:
        """Configure Grafana for subpath serving."""
        
        container = deployment['spec']['template']['spec']['containers'][0]
        
        if 'env' not in container:
            container['env'] = []
        
        container['env'].extend([
            {
                'name': 'GF_SERVER_ROOT_URL',
                'value': f'%(protocol)s://%(domain)s:{self.path_prefix}',
            },
            {
                'name': 'GF_SERVER_SERVE_FROM_SUB_PATH',
                'value': 'true',
            },
        ])
        
        return deployment
```

---

## Системы шаблонов

### Использование Jinja2

```python
from jinja2 import Environment, FileSystemLoader

class Jinja2Renderer(BaseRenderer):
    """Renderer using Jinja2 templates."""
    
    def __init__(self, template_dir: str):
        self.env = Environment(loader=FileSystemLoader(template_dir))
    
    def render_from_template(
        self,
        template_name: str,
        context: Dict[str, Any]
    ) -> str:
        """Render content from Jinja2 template."""
        
        template = self.env.get_template(template_name)
        return template.render(**context)
    
    def render(self, resources: Dict[str, Any]) -> Dict[str, Any]:
        """Render resources using templates."""
        
        context = self._build_context()
        
        for resource_type, resource in resources.items():
            if resource_type == 'configmap':
                # Рендеринг каждого конфигурационного файла из шаблона
                for key in resource['data'].keys():
                    template_name = f'{key}.j2'
                    resource['data'][key] = self.render_from_template(
                        template_name,
                        context
                    )
        
        return resources
    
    def _build_context(self) -> Dict[str, Any]:
        """Build template rendering context."""
        return {
            'namespace': self.namespace,
            'config': self.config,
            'endpoints': self.endpoints,
            'features': self.features,
        }
```

### Использование Python f-strings

```python
class FStringRenderer(BaseRenderer):
    """Simple renderer using Python f-strings."""
    
    def render_config(self, template: str, **kwargs) -> str:
        """Render configuration using f-string."""
        
        # Шаблоны f-string Python 3.12+
        return eval(f"f'''{template}'''", kwargs)
    
    def render(self, resources: Dict[str, Any]) -> Dict[str, Any]:
        """Render resources using f-strings."""
        
        config_template = """
server:
  http_port: {http_port}
  grpc_port: {grpc_port}

storage:
  endpoint: {storage_endpoint}
  bucket: {storage_bucket}
"""
        
        if 'configmap' in resources:
            content = config_template.format(
                http_port=self.http_port,
                grpc_port=self.grpc_port,
                storage_endpoint=self.storage.endpoint,
                storage_bucket=self.storage.bucket,
            )
            resources['configmap']['data']['config.yaml'] = content
        
        return resources
```

---

## Паттерны преобразований

### Паттерн 1: Внедрение меток

```python
def _inject_common_labels(self, resource: Dict) -> Dict:
    """Inject common labels to all resources."""
    
    common_labels = {
        'app.kubernetes.io/name': self.name,
        'app.kubernetes.io/instance': self.instance,
        'app.kubernetes.io/version': self.version,
        'app.kubernetes.io/component': self.component_type,
        'app.kubernetes.io/part-of': 'oculus',
        'app.kubernetes.io/managed-by': 'oculus-operator',
    }
    
    if 'metadata' in resource:
        if 'labels' not in resource['metadata']:
            resource['metadata']['labels'] = {}
        resource['metadata']['labels'].update(common_labels)
        
        # Также обновить selector labels, если присутствуют
        if 'spec' in resource and 'selector' in resource['spec']:
            if 'matchLabels' not in resource['spec']['selector']:
                resource['spec']['selector']['matchLabels'] = {}
            resource['spec']['selector']['matchLabels'].update(common_labels)
    
    return resource
```

### Паттерн 2: Внедрение аннотаций

```python
def _inject_annotations(self, resource: Dict) -> Dict:
    """Inject annotations for monitoring and management."""
    
    annotations = {
        'oculus.io/version': self.version,
        'oculus.io/config-checksum': self._calculate_config_checksum(),
        'prometheus.io/scrape': 'true',
        'prometheus.io/port': '8080',
        'prometheus.io/path': '/metrics',
    }
    
    if 'metadata' not in resource:
        resource['metadata'] = {}
    if 'annotations' not in resource['metadata']:
        resource['metadata']['annotations'] = {}
    
    resource['metadata']['annotations'].update(annotations)
    
    return resource

def _calculate_config_checksum(self) -> str:
    """Calculate checksum of configuration."""
    import hashlib
    import json
    
    config_str = json.dumps(self.config, sort_keys=True)
    return hashlib.sha256(config_str.encode()).hexdigest()[:8]
```

### Паттерн 3: Слияние ресурсов

```python
def _merge_resources(
    self,
    base: Dict[str, Any],
    override: Dict[str, Any]
) -> Dict[str, Any]:
    """Deep merge two resource dictionaries."""
    
    result = base.copy()
    
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = self._merge_resources(result[key], value)
        else:
            result[key] = value
    
    return result
```

---

## Тестирование рендереров

### Модульное тестирование

```python
import pytest
from your_renderer import CustomRenderer

class TestCustomRenderer:
    def test_render_adds_labels(self):
        """Test that renderer adds labels."""
        renderer = CustomRenderer("test-ns", {})
        
        resource = {
            'apiVersion': 'v1',
            'kind': 'Service',
            'metadata': {
                'name': 'test-service',
            },
        }
        
        rendered = renderer.transform_resource(resource)
        
        assert 'labels' in rendered['metadata']
        assert 'oculus.io/managed' in rendered['metadata']['labels']
    
    def test_template_rendering(self):
        """Test template rendering."""
        renderer = Jinja2Renderer('/templates')
        
        context = {'port': 8080, 'endpoint': 's3.example.com'}
        result = renderer.render_from_template('config.yaml', context)
        
        assert '8080' in result
        assert 's3.example.com' in result
```

### Интеграционное тестирование

```python
@pytest.mark.integration
def test_renderer_with_builder():
    """Test renderer integrates with builder."""
    
    # Сборка ресурсов
    builder = ComponentBuilder(config, "test-ns")
    resources = builder.build_resources()
    
    # Рендеринг ресурсов
    renderer = CustomRenderer("test-ns", config)
    rendered = renderer.render(resources)
    
    # Проверка применения преобразований
    assert 'oculus.io/managed' in rendered['deployment']['metadata']['labels']
    assert rendered['configmap']['data']['config.yaml'] != ''
```

---

## Лучшие практики

### 1. Проектирование рендереров

- ✅ Делайте рендереры сфокусированными и однозадачными
- ✅ Делайте преобразования идемпотентными
- ✅ Не модифицируйте входные данные, возвращайте новый dict
- ✅ Используйте понятные имена методов
- ✅ Документируйте преобразования

### 2. Управление шаблонами

- ✅ Храните шаблоны под контролем версий
- ✅ Используйте наследование шаблонов
- ✅ Валидируйте синтаксис шаблонов
- ✅ Тестируйте шаблоны с различными входными данными
- ✅ Документируйте переменные шаблонов

### 3. Производительность

- ✅ Кешируйте скомпилированные шаблоны
- ✅ Избегайте избыточных преобразований
- ✅ Используйте генераторы для больших наборов данных
- ✅ Профилируйте производительность рендеринга
- ✅ Оптимизируйте горячие пути

### 4. Обработка ошибок

```python
def render(self, resources: Dict[str, Any]) -> Dict[str, Any]:
    """Render resources with error handling."""
    
    try:
        return self._do_render(resources)
    except TemplateError as e:
        logger.error(f"Template rendering failed: {e}")
        raise RenderError(f"Failed to render template: {e}")
    except Exception as e:
        logger.error(f"Unexpected rendering error: {e}")
        raise
```

---

## Отладка рендереров

### Включение отладочного логирования

```python
import logging
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

class DebugRenderer(BaseRenderer):
    def render(self, resources: Dict[str, Any]) -> Dict[str, Any]:
        logger.debug(f"Rendering {len(resources)} resources")
        
        for resource_type, resource in resources.items():
            logger.debug(f"Before: {resource_type} = {resource}")
            rendered = self.transform_resource(resource)
            logger.debug(f"After: {resource_type} = {rendered}")
            resources[resource_type] = rendered
        
        return resources
```

### Режим Dry-Run

```python
def render(self, resources: Dict, dry_run: bool = False) -> Dict:
    """Render with optional dry-run mode."""
    
    if dry_run:
        print("Dry-run mode: showing transformations")
        for resource_type, resource in resources.items():
            print(f"\nBefore ({resource_type}):")
            print(yaml.dump(resource))
            
            rendered = self.transform_resource(resource)
            
            print(f"\nAfter ({resource_type}):")
            print(yaml.dump(rendered))
        
        return resources
    else:
        return self._do_render(resources)
```

---

## Следующие шаги

- [Пользовательские билдеры](custom-builders.md) — создание пользовательских билдеров
- [Добавление компонентов](adding-components.md) — полное руководство по компонентам
- [Архитектура](../architecture.md) — системная архитектура

