from flask import Blueprint, jsonify, request

from app.extensions import db
from app.grpc_client.client import verify_user_via_grpc
from app.models.category import Category

category_bp = Blueprint("category", __name__)


@category_bp.post("/category")
def create_category():
    auth_header = request.headers.get("Authorization", "")
    is_valid, verified_user_id, _roles = verify_user_via_grpc(auth_header)
    if not is_valid or not verified_user_id:
        return jsonify({"message": "Forbidden: invalid user or permissions"}), 403

    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"message": "name is required"}), 400

    category = Category(user_id=int(verified_user_id), name=name)
    db.session.add(category)
    db.session.commit()

    return jsonify(
        {"id": category.id, "user_id": category.user_id, "name": category.name}
    ), 201


@category_bp.get("/category")
def list_categories():
    auth_header = request.headers.get("Authorization", "")
    is_valid, verified_user_id, _roles = verify_user_via_grpc(auth_header)
    if not is_valid or not verified_user_id:
        return jsonify({"message": "Forbidden: invalid user or permissions"}), 403

    categories = Category.query.filter_by(user_id=int(verified_user_id)).all()
    return jsonify(
        [{"id": c.id, "user_id": c.user_id, "name": c.name} for c in categories]
    ), 200
