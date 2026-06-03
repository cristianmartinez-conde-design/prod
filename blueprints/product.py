from flask import Blueprint, request, jsonify, current_app, send_file
import io
import base64
from datetime import datetime
from app.cache import cache

product_bp = Blueprint('product', __name__)

# Get all products
@product_bp.route('/products', methods=['GET'])
@cache.cached(timeout=3600, key_prefix='all_products')
def get_products():
    container = current_app.config['PRODUCT_CONTAINER']
    items = list(container.read_all_items())
    return jsonify(items), 200