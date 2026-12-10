from unittest.mock import patch

import pytest
from app import create_app
from app.extensions import db


@pytest.fixture
def app():
    application = create_app()
    application.config["TESTING"] = True
    application.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"

    with application.app_context():
        db.create_all()
        yield application
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def mock_grpc_valid_user():
    with (
        patch(
            "app.views.record.verify_user_via_grpc",
            return_value=(True, "1", ["user"]),
        ),
        patch(
            "app.views.category.verify_user_via_grpc",
            return_value=(True, "1", ["user"]),
        ),
        patch(
            "app.views.account.verify_user_via_grpc",
            return_value=(True, "1", ["user"]),
        ),
        patch(
            "app.rpc.routes.verify_user_via_grpc",
            return_value=(True, "1", ["user"]),
        ),
    ):
        yield
