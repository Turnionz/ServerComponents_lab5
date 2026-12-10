import os
import threading
from concurrent import futures

import grpc
import jwt

from app.extensions import db
from app.generated import auth_pb2, auth_pb2_grpc
from app.grpc_server.interceptors import RBACServerInterceptor
from app.models.user import User


class AuthServiceServicer(auth_pb2_grpc.AuthServiceServicer):
    def __init__(self, flask_app):
        self.flask_app = flask_app

    def ValidateToken(self, request, context):
        token = request.token.strip()
        if not token:
            metadata = dict(context.invocation_metadata())
            auth_header = metadata.get("authorization", "")
            if auth_header.startswith("Bearer "):
                token = auth_header.split(" ", 1)[1].strip()

        if not token:
            return auth_pb2.ValidateTokenResponse(is_valid=False, user_id="", roles=[])

        secret = self.flask_app.config["JWT_SECRET_KEY"]
        algorithm = self.flask_app.config.get("JWT_ALGORITHM", "HS256")

        try:
            payload = jwt.decode(token, secret, algorithms=[algorithm])
        except jwt.PyJWTError:
            return auth_pb2.ValidateTokenResponse(is_valid=False, user_id="", roles=[])

        user_id = str(payload.get("sub", ""))
        with self.flask_app.app_context():
            user = db.session.get(User, int(user_id)) if user_id.isdigit() else None
            if not user:
                return auth_pb2.ValidateTokenResponse(
                    is_valid=False, user_id="", roles=[]
                )
            roles = [user.role]

        return auth_pb2.ValidateTokenResponse(
            is_valid=True,
            user_id=str(user.id),
            roles=roles,
        )


def start_grpc_server(flask_app) -> None:
    port = os.getenv("GRPC_PORT", "50051")
    secret = flask_app.config["JWT_SECRET_KEY"]
    algorithm = flask_app.config.get("JWT_ALGORITHM", "HS256")

    method_roles_map = {
        "/auth.AuthService/ValidateToken": ["user", "admin"],
    }
    interceptor = RBACServerInterceptor(
        method_roles_map=method_roles_map,
        secret_key=secret,
        algorithm=algorithm,
    )

    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10),
        interceptors=[interceptor],
    )
    auth_pb2_grpc.add_AuthServiceServicer_to_server(
        AuthServiceServicer(flask_app),
        server,
    )
    server.add_insecure_port(f"[::]:{port}")
    server.start()
    server.wait_for_termination()


def run_grpc_in_background(flask_app) -> None:
    if flask_app.config.get("TESTING"):
        return
    thread = threading.Thread(target=start_grpc_server, args=(flask_app,), daemon=True)
    thread.start()
