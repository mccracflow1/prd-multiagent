"""
Tests unitarios de modelos/schemas.
Equivalente a unitTestModels.cs en .NET (xUnit → pytest).
"""

import pytest
from app.models.schemas import (
    TokenPkceModel,
    ResponseServiceLoginModel,
    ServiceResponse,
    MessageModel,
    UserInfo,
    CredentialsModel,
    MfaInfoUserModel,
    GatewayResponse,
)


class TestTokenPkceModel:
    """Equivalente a resTokenPkceModelTest() en .NET."""

    def test_fields_are_mapped_correctly(self):
        model = TokenPkceModel(
            access_token="accessToken",
            expires_in=1234,
            ext_expires_in=1234,
            token_type="bearer",
        )
        assert model.access_token == "accessToken"
        assert model.expires_in == 1234
        assert model.ext_expires_in == 1234
        assert model.token_type == "bearer"

    def test_optional_fields_default_to_none(self):
        model = TokenPkceModel()
        assert model.access_token is None
        assert model.expires_in is None


class TestResponseServiceLoginModel:
    """Equivalente a ResponseServiceLoginModelTest() en .NET."""

    def test_nested_structure(self):
        model = ResponseServiceLoginModel(
            code=200,
            service_response=ServiceResponse(
                username="user",
                message=MessageModel(
                    groups=["group1"],
                    user=UserInfo(name="name_user"),
                ),
            ),
        )
        assert model.code == 200
        assert model.service_response.username == "user"
        assert model.service_response.message.user.name == "name_user"
        assert model.service_response.message.groups[0] == "group1"


class TestCredentialsModel:
    """Equivalente a CredentialsModelTest() en .NET."""

    def test_fields_are_set(self):
        model = CredentialsModel(username="username", password="pass")
        assert model.username == "username"
        assert model.password == "pass"

    def test_required_fields_raise_on_missing(self):
        with pytest.raises(Exception):
            CredentialsModel()


class TestMfaInfoUserModel:
    def test_alias_mapping(self):
        """El alias 'First name' / 'Last name' debe resolverse correctamente."""
        data = {
            "username": "jdoe",
            "group": ["admin"],
            "First name": "John",
            "Last name": "Doe",
        }
        model = MfaInfoUserModel.model_validate(data)
        assert model.username == "jdoe"
        assert model.first_name == "John"
        assert model.last_name == "Doe"
        assert "admin" in (model.group or [])


class TestGatewayResponse:
    def test_ok_response(self):
        resp = GatewayResponse(error=0, message="Success", values={"key": "val"}, code=200)
        assert resp.error == 0
        assert resp.code == 200

    def test_error_response(self):
        resp = GatewayResponse(error=1, message="Not found", code=404)
        assert resp.error == 1
        assert resp.values is None
