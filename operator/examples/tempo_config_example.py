#!/usr/bin/env python3
"""
Example demonstrating Tempo configuration generation using Pydantic models.
"""

from oculus_operator.configs.tempo import (
    TempoDistributorFullConfig,
    TempoIngesterFullConfig,
    TempoQuerierFullConfig,
    TempoCompactorFullConfig,
)


def main():
    """Generate Tempo configurations for all components."""
    namespace = "oculus-example"
    s3_endpoint = "${S3_ENDPOINT}"
    bucket_name = "${TEMPO_BUCKET_NAME:-tempo-data}"
    s3_region = "${S3_REGION:-us-east-1}"

    print("=" * 80)
    print("TEMPO DISTRIBUTOR CONFIGURATION")
    print("=" * 80)
    distributor = TempoDistributorFullConfig.from_oculus_spec(
        namespace=namespace,
        s3_endpoint=s3_endpoint,
        bucket_name=bucket_name,
        s3_region=s3_region,
    )
    print(distributor.to_yaml())

    print("\n" + "=" * 80)
    print("TEMPO INGESTER CONFIGURATION")
    print("=" * 80)
    ingester = TempoIngesterFullConfig.from_oculus_spec(
        namespace=namespace,
        s3_endpoint=s3_endpoint,
        bucket_name=bucket_name,
        s3_region=s3_region,
    )
    print(ingester.to_yaml())

    print("\n" + "=" * 80)
    print("TEMPO QUERIER CONFIGURATION")
    print("=" * 80)
    querier = TempoQuerierFullConfig.from_oculus_spec(
        namespace=namespace,
        s3_endpoint=s3_endpoint,
        bucket_name=bucket_name,
        s3_region=s3_region,
    )
    print(querier.to_yaml())

    print("\n" + "=" * 80)
    print("TEMPO COMPACTOR CONFIGURATION")
    print("=" * 80)
    compactor = TempoCompactorFullConfig.from_oculus_spec(
        namespace=namespace,
        s3_endpoint=s3_endpoint,
        bucket_name=bucket_name,
        s3_region=s3_region,
    )
    print(compactor.to_yaml())


if __name__ == "__main__":
    main()

