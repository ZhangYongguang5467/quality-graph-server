import pytest


@pytest.mark.asyncio
async def test_health_check(client):
    """Test the health check endpoint returns 200."""
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "quality-graph"
    assert data["database"] == "connected"
    assert data["redis"] == "connected"
