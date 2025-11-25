#!/usr/bin/env python3
"""
Example demonstrating Grafana configuration generation using Pydantic models.
"""

from oculus_operator.configs.grafana import (
    GrafanaFullConfig,
    GrafanaDatasourcesConfig,
)


def main():
    """Generate Grafana configurations."""
    namespace = "oculus-example"

    print("=" * 80)
    print("GRAFANA SERVER CONFIGURATION (grafana.ini)")
    print("=" * 80)
    grafana_config = GrafanaFullConfig.from_oculus_spec(
        namespace=namespace,
        domain="grafana.example.com",
    )
    print(grafana_config.to_ini())

    print("\n\n" + "=" * 80)
    print("GRAFANA WITH SUBPATH")
    print("=" * 80)
    grafana_subpath = GrafanaFullConfig.from_oculus_spec(
        namespace=namespace,
        domain="example.com",
        subpath="/grafana",
    )
    print(grafana_subpath.to_ini())

    print("\n\n" + "=" * 80)
    print("GRAFANA DATASOURCES (datasources.yaml)")
    print("=" * 80)
    datasources = GrafanaDatasourcesConfig.for_namespace(
        namespace=namespace,
        multitenancy_enabled=False,
    )
    print(datasources.to_yaml())

    print("\n\n" + "=" * 80)
    print("GRAFANA DATASOURCES WITH MULTITENANCY")
    print("=" * 80)
    datasources_mt = GrafanaDatasourcesConfig.for_namespace(
        namespace=namespace,
        multitenancy_enabled=True,
        default_tenant="production",
    )
    print(datasources_mt.to_yaml())


if __name__ == "__main__":
    main()

