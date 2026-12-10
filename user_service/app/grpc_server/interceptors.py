import grpc
import jwt


def _abort_handler(code: grpc.StatusCode, details: str):
    def abort(request, context):
        context.abort(code, details)

    return grpc.unary_unary_rpc_method_handler(abort)


class RBACServerInterceptor(grpc.ServerInterceptor):
    def __init__(
        self,
        method_roles_map: dict[str, list[str]],
        secret_key: str,
        algorithm: str = "HS256",
    ):
        self.method_roles_map = method_roles_map
        self.secret_key = secret_key
        self.algorithm = algorithm

    def _validate_and_check_roles(
        self, auth_header: str, required_roles: list[str]
    ) -> bool:
        if not auth_header.startswith("Bearer "):
            return False
        token = auth_header.split(" ", 1)[1].strip()
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
        except jwt.PyJWTError:
            return False

        user_roles = payload.get("roles")
        if not user_roles:
            single_role = payload.get("role")
            user_roles = [single_role] if single_role else []

        return any(role in required_roles for role in user_roles)

    def intercept_service(self, continuation, handler_call_details):
        method = handler_call_details.method
        required_roles = self.method_roles_map.get(method, [])
        if required_roles:
            metadata = dict(handler_call_details.invocation_metadata)
            token = metadata.get("authorization")

            if not token or not self._validate_and_check_roles(token, required_roles):
                return _abort_handler(
                    grpc.StatusCode.PERMISSION_DENIED,
                    "Access denied by gRPC RBAC Interceptor",
                )

        return continuation(handler_call_details)
