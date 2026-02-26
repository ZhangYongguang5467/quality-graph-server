"""Test data cleanup — runs first in test execution order."""
import pytest


@pytest.mark.asyncio
async def test_clean_data():
    """Clean up test data before test suite runs.

    Placeholder: add database cleanup logic when models are implemented.
    """
    pass
