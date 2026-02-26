from app.api.common.schemas_transformer import BaseSchemasTransformer


class V1SchemasTransformer(BaseSchemasTransformer):
    """V1 API schemas transformer (placeholder)."""

    def to_response(self, entity):  # type: ignore[override]
        raise NotImplementedError

    def to_entity(self, schema):  # type: ignore[override]
        raise NotImplementedError
