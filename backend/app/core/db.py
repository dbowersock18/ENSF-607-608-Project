# Database connection
import os
from sqlalchemy import create_engine

# Read the database connection URL.
database_url = os.environ["DATABASE_URL"]

# Create a database engine.
engine = create_engine(database_url, pool_pre_ping=True)
