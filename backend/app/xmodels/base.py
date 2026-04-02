# file: app/models/base.py


from sqlalchemy.orm import DeclarativeBase

# This is the common base class for all models
class Base(DeclarativeBase):
    pass
