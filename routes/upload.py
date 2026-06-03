from flask import Blueprint, render_template

download_bp = Blueprint('upload', __name__)

@download_bp.route('/upload')
def index():
    return render_template('upload/upload_data.html') 