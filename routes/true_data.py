from flask import Blueprint, render_template

true_data_bp = Blueprint('true_data', __name__)

@true_data_bp.route('/true_data')
def index():
    return render_template('true_data/true_data.html') 