"""Run once after the tables are created to seed a few demo HCPs and materials:
    python seed_data.py
"""
from app.database import SessionLocal, Base, engine
from app import models

Base.metadata.create_all(bind=engine)
db = SessionLocal()

hcps = [
    models.HCP(name="Dr. Priya Sharma", specialty="Oncology", hospital="Tata Memorial Hospital"),
    models.HCP(name="Dr. Rakesh Mehta", specialty="Cardiology", hospital="Fortis Hospital"),
    models.HCP(name="Dr. Anjali Rao", specialty="Endocrinology", hospital="Kokilaben Hospital"),
]

materials = [
    models.Material(name="OncoBoost Phase III Data Sheet", kind="material", product="OncoBoost"),
    models.Material(name="CardioSafe Efficacy Brochure", kind="material", product="CardioSafe"),
    models.Material(name="OncoBoost 50mg Sample Pack", kind="sample", product="OncoBoost"),
    models.Material(name="CardioSafe 20mg Sample Pack", kind="sample", product="CardioSafe"),
]

for h in hcps:
    exists = db.query(models.HCP).filter(models.HCP.name == h.name).first()
    if not exists:
        db.add(h)

for m in materials:
    exists = db.query(models.Material).filter(models.Material.name == m.name).first()
    if not exists:
        db.add(m)

db.commit()
db.close()
print("Seed data inserted.")
