from flask import Blueprint, jsonify, request

from app.extensions import db
from app.grpc_client.client import verify_user_via_grpc
from app.models.account import Account

account_bp = Blueprint("account", __name__)


@account_bp.post("/account")
def create_account():
    auth_header = request.headers.get("Authorization", "")
    is_valid, verified_user_id, _roles = verify_user_via_grpc(auth_header)
    if not is_valid or not verified_user_id:
        return jsonify({"message": "Forbidden: invalid user or permissions"}), 403

    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    balance = float(data.get("balance", 0.0))
    if not name:
        return jsonify({"message": "name is required"}), 400

    account = Account(
        user_id=int(verified_user_id),
        name=name,
        balance=balance,
    )
    db.session.add(account)
    db.session.commit()

    return jsonify(
        {
            "id": account.id,
            "user_id": account.user_id,
            "name": account.name,
            "balance": account.balance,
        }
    ), 201


@account_bp.get("/account")
def list_accounts():
    auth_header = request.headers.get("Authorization", "")
    is_valid, verified_user_id, _roles = verify_user_via_grpc(auth_header)
    if not is_valid or not verified_user_id:
        return jsonify({"message": "Forbidden: invalid user or permissions"}), 403

    accounts = Account.query.filter_by(user_id=int(verified_user_id)).all()
    return jsonify(
        [
            {
                "id": a.id,
                "user_id": a.user_id,
                "name": a.name,
                "balance": a.balance,
            }
            for a in accounts
        ]
    ), 200
