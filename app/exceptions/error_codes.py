"""Error code definitions following XXYYZZ format.

XX: Module (10=project, 20=collection, 30=push, 40=stage, 50=rule)
YY: Feature identifier
ZZ: Specific error number
"""


class ErrorCode:
    # General errors (10YYZZ)
    GENERAL_ERROR = "100000"
    RESOURCE_NOT_FOUND = "100001"

    # Authentication/Authorization errors (20YYZZ)
    AUTHENTICATION_ERROR = "200001"
    AUTHORIZATION_ERROR = "200002"

    # Validation errors (30YYZZ)
    VALIDATION_ERROR = "300001"
    REQUIRED_FIELD_MISSING = "300002"
    INVALID_FIELD_FORMAT = "300003"
    INVALID_OPERATION = "300004"

    # Database errors (50YYZZ)
    DATABASE_ERROR = "500001"
    CANNOT_CREATE = "500002"
    CANNOT_UPDATE = "500003"
    CANNOT_DELETE = "500004"
    DUPLICATE_KEY = "500005"

    # Collection errors (2001ZZ)
    COLLECT_FAILED = "200101"
    COLLECT_VALIDATION_FAILED = "200102"
    COLLECT_TRANSFORM_FAILED = "200103"

    # GitLab errors (2002ZZ)
    GITLAB_PROJECT_NOT_CONFIGURED = "200201"
    GITLAB_API_ERROR = "200202"

    # SonarQube errors (2003ZZ)
    SONARQUBE_PROJECT_NOT_CONFIGURED = "200301"
    SONARQUBE_API_ERROR = "200302"

    # ZenTao errors (2004ZZ)
    ZENTAO_PROJECT_NOT_CONFIGURED = "200401"
    ZENTAO_API_ERROR = "200402"

    # Confluence errors (2005ZZ)
    CONFLUENCE_SPACE_NOT_CONFIGURED = "200501"
    CONFLUENCE_API_ERROR = "200502"

    # Offline errors (2006ZZ)
    OFFLINE_DATA_INVALID = "200601"

    # External service errors (60YYZZ)
    EXTERNAL_SERVICE_ERROR = "600001"

    # System errors (90YYZZ)
    SYSTEM_ERROR = "900001"
    UNEXPECTED_ERROR = "900999"


class ErrorMessage:
    """Error messages mapped to error codes."""

    MESSAGES: dict[str, str] = {
        ErrorCode.GENERAL_ERROR: "General error occurred",
        ErrorCode.RESOURCE_NOT_FOUND: "Resource not found",
        ErrorCode.AUTHENTICATION_ERROR: "Authentication failed",
        ErrorCode.AUTHORIZATION_ERROR: "Permission denied",
        ErrorCode.VALIDATION_ERROR: "Invalid input data",
        ErrorCode.REQUIRED_FIELD_MISSING: "Required field is missing",
        ErrorCode.INVALID_FIELD_FORMAT: "Invalid field format",
        ErrorCode.INVALID_OPERATION: "Invalid operation",
        ErrorCode.DATABASE_ERROR: "Database error occurred",
        ErrorCode.CANNOT_CREATE: "Cannot create data",
        ErrorCode.CANNOT_UPDATE: "Cannot update data",
        ErrorCode.CANNOT_DELETE: "Cannot delete data",
        ErrorCode.DUPLICATE_KEY: "Duplicate key",
        ErrorCode.COLLECT_FAILED: "Metric collection failed",
        ErrorCode.COLLECT_VALIDATION_FAILED: "Collected data validation failed",
        ErrorCode.COLLECT_TRANSFORM_FAILED: "Collected data transformation failed",
        ErrorCode.GITLAB_PROJECT_NOT_CONFIGURED: "GitLab project ID not configured for this project",
        ErrorCode.GITLAB_API_ERROR: "GitLab API request failed",
        ErrorCode.SONARQUBE_PROJECT_NOT_CONFIGURED: "SonarQube project key not configured for this project",
        ErrorCode.SONARQUBE_API_ERROR: "SonarQube API request failed",
        ErrorCode.ZENTAO_PROJECT_NOT_CONFIGURED: "ZenTao project ID not configured for this project",
        ErrorCode.ZENTAO_API_ERROR: "ZenTao API request failed",
        ErrorCode.CONFLUENCE_SPACE_NOT_CONFIGURED: "Confluence space key not configured for this project",
        ErrorCode.CONFLUENCE_API_ERROR: "Confluence API request failed",
        ErrorCode.OFFLINE_DATA_INVALID: "Invalid offline metric data",
        ErrorCode.EXTERNAL_SERVICE_ERROR: "External service error occurred",
        ErrorCode.SYSTEM_ERROR: "System error occurred",
        ErrorCode.UNEXPECTED_ERROR: "Unexpected error occurred",
    }

    @classmethod
    def get_message(cls, error_code: str, default: str | None = None) -> str:
        return cls.MESSAGES.get(error_code, default or "An unknown error occurred")
