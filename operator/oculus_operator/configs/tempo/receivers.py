"""Tempo receiver configuration models."""

from pydantic import Field
from oculus_operator.configs.base import BaseConfig


class TempoGRPCEndpointConfig(BaseConfig):
    """GRPC endpoint configuration."""

    endpoint: str = Field(default="0.0.0.0:4317")


class TempoHTTPEndpointConfig(BaseConfig):
    """HTTP endpoint configuration."""

    endpoint: str = Field(default="0.0.0.0:4318")


class TempoOTLPProtocolsConfig(BaseConfig):
    """OTLP protocols configuration."""

    grpc: TempoGRPCEndpointConfig = Field(default_factory=TempoGRPCEndpointConfig)
    http: TempoHTTPEndpointConfig = Field(default_factory=TempoHTTPEndpointConfig)


class TempoOTLPConfig(BaseConfig):
    """OTLP receiver configuration."""

    protocols: TempoOTLPProtocolsConfig = Field(default_factory=TempoOTLPProtocolsConfig)


class TempoJaegerThriftHTTPConfig(BaseConfig):
    """Jaeger Thrift HTTP configuration."""

    endpoint: str = Field(default="0.0.0.0:14268")


class TempoJaegerGRPCConfig(BaseConfig):
    """Jaeger gRPC configuration."""

    endpoint: str = Field(default="0.0.0.0:14250")


class TempoJaegerProtocolsConfig(BaseConfig):
    """Jaeger protocols configuration."""

    thrift_http: TempoJaegerThriftHTTPConfig = Field(
        default_factory=TempoJaegerThriftHTTPConfig
    )
    grpc: TempoJaegerGRPCConfig = Field(default_factory=TempoJaegerGRPCConfig)


class TempoJaegerConfig(BaseConfig):
    """Jaeger receiver configuration."""

    protocols: TempoJaegerProtocolsConfig = Field(default_factory=TempoJaegerProtocolsConfig)


class TempoZipkinConfig(BaseConfig):
    """Zipkin receiver configuration."""

    endpoint: str = Field(default="0.0.0.0:9411")


class TempoReceiversConfig(BaseConfig):
    """All receivers configuration."""

    otlp: TempoOTLPConfig = Field(default_factory=TempoOTLPConfig)
    jaeger: TempoJaegerConfig = Field(default_factory=TempoJaegerConfig)
    zipkin: TempoZipkinConfig = Field(default_factory=TempoZipkinConfig)

