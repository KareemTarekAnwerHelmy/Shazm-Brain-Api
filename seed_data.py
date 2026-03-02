import sys
import os
import uuid
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.session import SessionLocal
from app.models.client import Client
from app.models.report import Report
from app.models.document import Document
from app.models.risk_score import RiskScore
from app.models.clause import Clause
from app.models.system_module import SystemModule
from app.models.user import User

def seed():
    db = SessionLocal()
    
    # 1. Get or create a sample user
    user = db.query(User).filter(User.email == "admin").first()
    if not user:
        print("Admin user not found, run create_simple_admin.py first.")
        return

    # 2. Seed Clients
    client_data = [
        {"name": "Acme Corp", "industry": "Logistics", "status": "Active", "mrr": 4200.0, "contact_email": "sarah@acme.co", "projects": 4},
        {"name": "Stark Industries", "industry": "Defense", "status": "Active", "mrr": 8500.0, "contact_email": "tony@stark.com", "projects": 2},
        {"name": "Wayne Enterprises", "industry": "Finance", "status": "Onboarding", "mrr": 12000.0, "contact_email": "bruce@wayne.co", "projects": 1},
    ]
    
    for c_info in client_data:
        client = db.query(Client).filter(Client.name == c_info["name"]).first()
        if not client:
            client = Client(
                name=c_info["name"],
                industry=c_info["industry"],
                status=c_info["status"],
                mrr=c_info["mrr"],
                contact_email=c_info["contact_email"],
                projects_active=c_info["projects"]
            )
            db.add(client)
            db.commit()
            db.refresh(client)
            print(f"Created client {client.name}")

            # 3. Seed Reports for Client
            report = Report(
                client_id=client.id,
                title="Q3 Compliance Audit",
                module="Legal Brain",
                size_mb=2.4,
                file_type="PDF"
            )
            db.add(report)
            print(f"Added report for {client.name}")
    
    # 4. Seed Documents for Legal Dashboard
    doc_data = [
        {"name": "Master_Services_Agreement_Q3.pdf", "type": "PDF", "status": "Analyzed", "risk": "Low", "nodes": 842},
        {"name": "NDA_TechCorp_Final.docx", "type": "DOCX", "status": "Processing", "risk": "Pending", "nodes": 156},
        {"name": "Vendor_Contract_Renew.pdf", "type": "PDF", "status": "Action Required", "risk": "High", "nodes": 620},
    ]

    for d_info in doc_data:
        doc = db.query(Document).filter(Document.name == d_info["name"]).first()
        if not doc:
            doc = Document(
                user_id=user.id,
                name=d_info["name"],
                type=d_info["type"],
                status=d_info["status"],
                risk_level=d_info["risk"],
                nodes_count=d_info["nodes"]
            )
            db.add(doc)
            db.commit()
            db.refresh(doc)
            print(f"Created document {doc.name}")

            # 5. Seed Risk Scores
            categories = ["Financial", "Operational", "Compliance", "Reputational", "Security"]
            import random
            for cat in categories:
                rs = RiskScore(document_id=doc.id, category=cat, score=random.randint(20, 90))
                db.add(rs)
            
            # 6. Seed Clauses
            clause_types = ["Liability", "Termination", "Payment", "Confidentiality", "Indemnity"]
            for ct in clause_types:
                cl = Clause(document_id=doc.id, clause_type=ct, count=random.randint(5, 50))
                db.add(cl)
    
    # 7. Seed System Modules
    module_data = [
        {
            "name": "Legal Brain",
            "status": "Core Active",
            "phase": "Phase 1",
            "description": "Enterprise-grade contract analysis and risk mapping.",
            "progress": 100,
            "icon": "Shield"
        },
        {
            "name": "Adviser Brain",
            "status": "Under Development",
            "phase": "Phase 2",
            "description": "Strategic aggregation insights and market intelligence.",
            "progress": 45,
            "icon": "BrainCircuit"
        },
        {
            "name": "Marketing Brain",
            "status": "Neural Link Inactive",
            "phase": "Phase 4",
            "description": "Autonomous campaign optimization and lead scoring.",
            "progress": 15,
            "icon": "TrendingUp"
        }
    ]

    for m_info in module_data:
        module = db.query(SystemModule).filter(SystemModule.name == m_info["name"]).first()
        if not module:
            module = SystemModule(**m_info)
            db.add(module)
            print(f"Created system module {module.name}")
        else:
            # Update existing for fresh dev data
            for key, value in m_info.items():
                setattr(module, key, value)
            print(f"Updated system module {module.name}")
    
    db.commit()
    print("Seeding complete.")
    db.close()

if __name__ == "__main__":
    seed()
