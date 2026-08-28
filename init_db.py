import os
from app import create_app
from backend.database.models import db, IssuerRecord
import json

def init_db():
    app = create_app()
    with app.app_context():
        db.create_all()
        
        if IssuerRecord.query.count() == 0:
            print("Populating mock issuer data...")
            mock_records = [
                IssuerRecord(
                    document_id_string="CERT123",
                    issuer_name="Demo University",
                    subject_name="Rahul",
                    document_type="Degree Certificate",
                    issue_date=None,
                    status="ACTIVE",
                    data_payload=json.dumps({"degree": "B.Tech IT", "year": "2024"})
                ),
                IssuerRecord(
                    document_id_string="INV-9921",
                    issuer_name="TechCorp Solutions",
                    subject_name="Client A",
                    document_type="Invoice",
                    issue_date=None,
                    status="ACTIVE",
                    data_payload=json.dumps({"amount": "5000", "currency": "USD"})
                )
            ]
            db.session.add_all(mock_records)
            db.session.commit()
            print("Mock data inserted.")
        else:
            print("Database already initialized.")

if __name__ == '__main__':
    init_db()
