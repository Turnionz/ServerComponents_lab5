import os

import grpc

from app.generated import auth_pb2, auth_pb2_grpc
from app.grpc_client.interceptors import AuthMetadataClientInterceptor


def verify_user_via_grpc(token: str) -> tuple[bool, str | None, list[str]]:
    if not token:
        return False, None, []

    raw_token = token.split(" ", 1)[1].strip() if token.startswith("Bearer ") else token
    target = os.getenv("USER_GRPC_HOST", "user-service:50051")

    base_channel = grpc.insecure_channel(target)
    intercepted_channel = grpc.intercept_channel(
        base_channel,
        AuthMetadataClientInterceptor(raw_token),
    )
    stub = auth_pb2_grpc.AuthServiceStub(intercepted_channel)

    try:
        response = stub.ValidateToken(
            auth_pb2.ValidateTokenRequest(token=raw_token),
            timeout=3.0,
        )
        return response.is_valid, response.user_id, list(response.roles)
    except grpc.RpcError:
        return False, None, []
    finally:
        base_channel.close()
