"""Tests for the Speedtest Tracker API client."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import pytest
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.speedtest_tracker.api import (
    SpeedtestTrackerApiClient,
    SpeedtestTrackerApiClientAuthenticationError,
    SpeedtestTrackerApiClientCommunicationError,
    SpeedtestTrackerApiClientForbiddenError,
    SpeedtestTrackerApiClientInvalidResponseError,
)
from custom_components.speedtest_tracker.const import LATEST_PATH, RUN_PATH, STATS_PATH

BASE_URL = "https://speedtest.example.com"


def _make_client(hass: HomeAssistant) -> SpeedtestTrackerApiClient:
    return SpeedtestTrackerApiClient(
        async_get_clientsession(hass),
        BASE_URL,
        "test-token",
        10,
        True,
    )


async def test_get_latest_result_ok(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """A 200 response with data is returned as-is."""
    aioclient_mock.get(
        f"{BASE_URL}{LATEST_PATH}",
        json={"data": {"status": "completed"}, "message": "ok"},
    )
    client = _make_client(hass)

    result = await client.get_latest_result()

    assert result["data"]["status"] == "completed"
    assert aioclient_mock.mock_calls[0][0] == "GET"
    assert aioclient_mock.mock_calls[0][3]["Authorization"] == "Bearer test-token"
    assert aioclient_mock.mock_calls[0][3]["Accept"] == "application/json"


async def test_get_stats_ok(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(
        f"{BASE_URL}{STATS_PATH}",
        json={"data": {"total_results": 3}, "message": "ok"},
    )
    client = _make_client(hass)

    result = await client.get_stats()

    assert result["data"]["total_results"] == 3


async def test_run_speedtest_posts(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.post(
        f"{BASE_URL}{RUN_PATH}",
        json={
            "data": {"status": "running"},
            "message": "Speedtest added to the queue.",
        },
    )
    client = _make_client(hass)

    result = await client.run_speedtest()

    assert result["data"]["status"] == "running"
    assert aioclient_mock.mock_calls[0][0] == "POST"


async def test_unauthenticated_raises_auth_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(f"{BASE_URL}{LATEST_PATH}", status=401)
    client = _make_client(hass)

    with pytest.raises(SpeedtestTrackerApiClientAuthenticationError):
        await client.get_latest_result()


async def test_forbidden_raises_forbidden_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(f"{BASE_URL}{LATEST_PATH}", status=403)
    client = _make_client(hass)

    with pytest.raises(SpeedtestTrackerApiClientForbiddenError):
        await client.get_latest_result()


async def test_server_error_raises_communication_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(f"{BASE_URL}{LATEST_PATH}", status=500, text="boom")
    client = _make_client(hass)

    with pytest.raises(SpeedtestTrackerApiClientCommunicationError):
        await client.get_latest_result()


async def test_missing_data_key_raises_invalid_response(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(f"{BASE_URL}{LATEST_PATH}", json={"message": "ok"})
    client = _make_client(hass)

    with pytest.raises(SpeedtestTrackerApiClientInvalidResponseError):
        await client.get_latest_result()


async def test_non_dict_payload_raises_invalid_response(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(f"{BASE_URL}{LATEST_PATH}", json=["unexpected", "list"])
    client = _make_client(hass)

    with pytest.raises(SpeedtestTrackerApiClientInvalidResponseError):
        await client.get_latest_result()


async def test_connection_error_raises_communication_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(f"{BASE_URL}{LATEST_PATH}", exc=TimeoutError())
    client = _make_client(hass)

    with pytest.raises(SpeedtestTrackerApiClientCommunicationError):
        await client.get_latest_result()
