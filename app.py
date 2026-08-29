from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS
from config import Config
import os

def create_app(config_class=Config):
    app = Flask(__name__, 
                template_folder='frontend/templates',
                static_folder='frontend/static')
    
    app.config.from_object(config_class)
    
    CORS(app)
    
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)

    # Custom Jinja filter for extracting file basenames
    app.jinja_env.filters['basename'] = lambda p: os.path.basename(p) if p else ''

    from backend.database.models import db
    db.init_app(app)
    
    with app.app_context():
        db.create_all()

    from backend.routes.api import api_bp
    app.register_blueprint(api_bp, url_prefix='/api')
    
    @app.route('/')
    def index():
        return render_template('index.html')
        
    @app.route('/dashboard')
    def dashboard():
        return render_template('dashboard.html')
        
    @app.route('/upload')
    def upload():
        return render_template('upload.html')
        
    @app.route('/result/<verification_id>')
    def result(verification_id):
        from backend.database.models import VerificationResult
        ver = VerificationResult.query.filter_by(verification_id=verification_id).first()
        return render_template('result.html', verification_id=verification_id, ver=ver)
        
    @app.route('/history')
    def history():
        return render_template('history.html')
        
    @app.route('/issuer')
    def issuer():
        return render_template('issuer.html')
        
    @app.route('/report/<verification_id>')
    def report(verification_id):
        from backend.database.models import VerificationResult
        ver = VerificationResult.query.filter_by(verification_id=verification_id).first()
        return render_template('report.html', verification_id=verification_id, ver=ver)

    @app.route('/uploads/<path:filename>')
    def serve_upload(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

    @app.route('/static/<path:filename>')
    def custom_static(filename):
        return send_from_directory(app.static_folder, filename)

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, port=5000)
