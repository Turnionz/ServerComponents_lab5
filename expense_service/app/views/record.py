from flask import Blueprint, jsonify, request

from app.extensions import db
from app.grpc_client.client import verify_user_via_grpc
from app.models.record import Record

record_bp = Blueprint("record", __name__)


@record_bp.post("/record")
def create_record():
    auth_header = request.headers.get("Authorization", "")
    is_valid, verified_user_id, _roles = verify_user_via_grpc(auth_header)
    if not is_valid or not verified_user_id:
        return jsonify({"message": "Forbidden: invalid user or permissions"}), 403

    data = request.get_json(silent=True) or {}
    category_id = data.get("category_id")
    amount = data.get("amount")
    account_id = data.get("account_id")

    if category_id is None or amount is None:
        return jsonify({"message": "category_id and amount are required"}), 400

    record = Record(
        user_id=int(verified_user_id),
        category_id=int(category_id),
        account_id=int(account_id) if account_id is not None else None,
        amount=float(amount),
    )
    db.session.add(record)
    db.session.commit()

    return jsonify(
        {
            "id": record.id,
            "user_id": record.user_id,
            "category_id": record.category_id,
            "amount": record.amount,
        }
    ), 201


@record_bp.get("/record")
def list_records():
    auth_header = request.headers.get("Authorization", "")
    is_valid, verified_user_id, _roles = verify_user_via_grpc(auth_header)
    if not is_valid or not verified_user_id:
        return jsonify({"message": "Forbidden: invalid user or permissions"}), 403

    records = Record.query.filter_by(user_id=int(verified_user_id)).all()
    return jsonify(
        [
            {
                "id": r.id,
                "user_id": r.user_id,
                "category_id": r.category_id,
                "account_id": r.account_id,
                "amount": r.amount,
            }
            for r in records
        ]
    ), 200
