from flask import Blueprint, jsonify, request

from app.extensions import db
from app.grpc_client.client import verify_user_via_grpc
from app.models.record import Record

rpc_bp = Blueprint("rpc", __name__)


def _rpc_error(req_id, code: int, message: str) -> dict:
    return {
        "jsonrpc": "2.0",
        "error": {"code": code, "message": message},
        "id": req_id,
    }


def _handle_single_call(item: dict, auth_header: str) -> dict | None:
    if not isinstance(item, dict) or item.get("jsonrpc") != "2.0":
        return _rpc_error(None, -32600, "Invalid Request")

    req_id = item.get("id")
    method = item.get("method")
    params = item.get("params") or {}

    if not isinstance(method, str) or not isinstance(params, dict):
        return _rpc_error(req_id, -32600, "Invalid Request")

    is_valid, verified_user_id, _roles = verify_user_via_grpc(auth_header)
    if not is_valid or not verified_user_id:
        return _rpc_error(req_id, -32600, "Forbidden: user validation failed")

    if method == "create_record":
        category_id = params.get("category_id")
        amount = params.get("amount")
        account_id = params.get("account_id")
        user_id = params.get("user_id", int(verified_user_id))

        if category_id is None or amount is None:
            return _rpc_error(
                req_id, -32602, "Invalid params: category_id and amount required"
            )

        if str(user_id) != str(verified_user_id):
            return _rpc_error(req_id, -32600, "Forbidden: user_id mismatch")

        record = Record(
            user_id=int(user_id),
            category_id=int(category_id),
            account_id=int(account_id) if account_id is not None else None,
            amount=float(amount),
        )
        db.session.add(record)
        db.session.commit()

        if req_id is None:
            return None
        return {
            "jsonrpc": "2.0",
            "result": {"record_id": record.id, "status": "created"},
            "id": req_id,
        }

    if method == "get_records":
        records = Record.query.filter_by(user_id=int(verified_user_id)).all()
        result = [
            {
                "record_id": r.id,
                "category_id": r.category_id,
                "amount": r.amount,
            }
            for r in records
        ]
        if req_id is None:
            return None
        return {"jsonrpc": "2.0", "result": result, "id": req_id}

    return _rpc_error(req_id, -32601, f"Method not found: {method}")


@rpc_bp.post("/rpc")
def json_rpc_endpoint():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify(_rpc_error(None, -32700, "Parse error")), 400

    auth_header = request.headers.get("Authorization", "")

    if isinstance(payload, list):
        if not payload:
            return jsonify(_rpc_error(None, -32600, "Invalid Request")), 400
        responses = []
        for item in payload:
            res = _handle_single_call(item, auth_header)
            if res is not None:
                responses.append(res)
        return jsonify(responses), 200

    if isinstance(payload, dict):
        res = _handle_single_call(payload, auth_header)
        if res is None:
            return "", 204
        return jsonify(res), 200

    return jsonify(_rpc_error(None, -32600, "Invalid Request")), 400
