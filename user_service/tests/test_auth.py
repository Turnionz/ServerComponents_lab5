import grpc
from app.grpc_server.interceptors import RBACServerInterceptor
from flask_jwt_extended import create_access_token


def test_register_and_login(client):
    reg_res = client.post(
        "/register",
        json={"username": "alice", "password": "secret", "role": "user"},
    )
    assert reg_res.status_code == 201
    assert reg_res.get_json()["username"] == "alice"

    login_res = client.post(
        "/login",
        json={"username": "alice", "password": "secret"},
    )
    assert login_res.status_code == 200
    body = login_res.get_json()
    assert "access_token" in body
    assert body["role"] == "user"


def test_rbac_interceptor_blocks_missing_token(app):
    interceptor = RBACServerInterceptor(
        method_roles_map={"/auth.AuthService/ValidateToken": ["admin"]},
        secret_key=app.config["JWT_SECRET_KEY"],
    )

    class DummyDetails:
        method = "/auth.AuthService/ValidateToken"
        invocation_metadata = ()

    called = False

    def continuation(_details):
        nonlocal called
        called = True
        return "ok"

    handler = interceptor.intercept_service(continuation, DummyDetails())
    assert not called
    assert isinstance(handler, grpc.RpcMethodHandler)


def test_rbac_interceptor_allows_valid_role(app):
    with app.app_context():
        token = create_access_token(identity="1", additional_claims={"roles": ["user"]})

    interceptor = RBACServerInterceptor(
        method_roles_map={"/auth.AuthService/ValidateToken": ["user", "admin"]},
        secret_key=app.config["JWT_SECRET_KEY"],
    )

    class DummyDetails:
        method = "/auth.AuthService/ValidateToken"
        invocation_metadata = (("authorization", f"Bearer {token}"),)

    handler = interceptor.intercept_service(lambda _d: "allowed", DummyDetails())
    assert handler == "allowed"
