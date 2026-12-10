"""Tests for contacts linked to proposals, orders and invoices."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from dolibarr_mcp.config import Config
from dolibarr_mcp.dolibarr_client import DolibarrClient, DolibarrValidationError
from dolibarr_mcp.dolibarr_mcp_server import _all_tools, _summarize_document_contact

BASE = "https://test.dolibarr.com/api/index.php"


def _response(*bodies, status=200):
    response = AsyncMock()
    response.status = status
    response.text.side_effect = list(bodies)
    return response


@pytest.fixture
def client():
    return DolibarrClient(Config(dolibarr_url=BASE, api_key="test_key"))


@pytest.mark.asyncio
class TestDocumentContacts:
    @pytest.mark.parametrize(
        "document_type,endpoint",
        [("proposal", "proposals"), ("order", "orders"), ("invoice", "invoices")],
    )
    @patch("aiohttp.ClientSession.request")
    async def test_add_document_contact(self, mock_request, client, document_type, endpoint):
        mock_request.return_value.__aenter__.return_value = _response('{"success": {"code": 200}}')

        async with client:
            await client.add_document_contact(document_type, 5, 12, role="BILLING")

        args, kwargs = mock_request.call_args
        assert args[:2] == ("POST", f"{BASE}/{endpoint}/5/contact/12/BILLING")
        assert kwargs["params"] == {"source": "external"}

    @patch("aiohttp.ClientSession.request")
    async def test_add_document_contact_defaults_to_customer(self, mock_request, client):
        mock_request.return_value.__aenter__.return_value = _response('{"success": {"code": 200}}')

        async with client:
            await client.add_document_contact("proposal", 5, 12)

        assert mock_request.call_args.args[1] == f"{BASE}/proposals/5/contact/12/CUSTOMER"

    @patch("aiohttp.ClientSession.request")
    async def test_get_document_contacts(self, mock_request, client):
        contacts = [{"id": "12", "code": "CUSTOMER", "source": "external", "lastname": "Doe"}]
        mock_request.return_value.__aenter__.return_value = _response(json.dumps(contacts))

        async with client:
            result = await client.get_document_contacts("invoice", 7)

        assert mock_request.call_args.args[:2] == ("GET", f"{BASE}/invoices/7/contacts")
        assert result == contacts

    @patch("aiohttp.ClientSession.request")
    async def test_delete_document_contact(self, mock_request, client):
        mock_request.return_value.__aenter__.return_value = _response('{"id": 5}')

        async with client:
            await client.delete_document_contact("order", 5, 12, "SHIPPING")

        assert mock_request.call_args.args[:2] == ("DELETE", f"{BASE}/orders/5/contact/12/SHIPPING")

    @patch("aiohttp.ClientSession.request")
    async def test_invalid_role_reports_dolibarr_message(self, mock_request, client):
        message = "Combo of Source=external and Type=NOPE not found in dictionary with active proposal contact types"
        mock_request.return_value.__aenter__.return_value = _response(
            json.dumps({"error": {"code": 400, "message": f"Bad Request: {message}"}}), status=400
        )

        async with client:
            with pytest.raises(DolibarrValidationError) as excinfo:
                await client.add_document_contact("proposal", 5, 12, role="NOPE")

        assert message in excinfo.value.response_data["message"]

    async def test_unknown_document_type(self, client):
        with pytest.raises(ValueError):
            await client.get_document_contacts("ticket", 1)

    @patch("aiohttp.ClientSession.request")
    async def test_get_contacts_filtered_by_customer(self, mock_request, client):
        mock_request.return_value.__aenter__.return_value = _response("[]")

        async with client:
            await client.get_contacts(limit=10, customer_id=3)

        assert mock_request.call_args.kwargs["params"] == {"limit": 10, "thirdparty_ids": "3"}

    @patch("aiohttp.ClientSession.request")
    async def test_get_contacts_filtered_empty_404(self, mock_request, client):
        mock_request.return_value.__aenter__.return_value = _response(
            '{"error": {"code": 404, "message": "Not Found: No contacts found"}}', status=404
        )

        async with client:
            assert await client.get_contacts(customer_id=3) == []


def test_summarize_document_contact():
    summary = _summarize_document_contact(
        {
            "id": "12",
            "rowid": "99",
            "code": "CUSTOMER",
            "libelle": "Customer contact",
            "source": "external",
            "socid": "3",
            "firstname": "Jane",
            "lastname": "Doe",
            "email": "jane.doe@example.com",
            "statuscontact": "1",
        }
    )
    assert summary == {
        "contact_id": 12,
        "role": "CUSTOMER",
        "role_label": "Customer contact",
        "source": "external",
        "firstname": "Jane",
        "lastname": "Doe",
        "email": "jane.doe@example.com",
        "socid": 3,
    }


def test_document_contact_tools_registered():
    names = {tool.name for tool in _all_tools()}
    assert {"get_document_contacts", "add_document_contact", "delete_document_contact"} <= names
