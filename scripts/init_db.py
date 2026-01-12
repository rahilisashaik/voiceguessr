"""
Script to initialize the database with sample voice data.
This is a placeholder - in production, you'll populate this from Common Voice dataset.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from sqlalchemy import create_engine
from app.config import settings
from app.models import Base
import uuid

# Create tables
engine = create_engine(settings.database_url)
Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")
print("\nNote: Populate voices table with Common Voice data using a separate script.")

