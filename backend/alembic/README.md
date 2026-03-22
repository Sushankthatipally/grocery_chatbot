This project now targets MongoDB for receipt and chat persistence.

The previous Alembic note is obsolete because the backend no longer uses SQLAlchemy migrations for
its primary data store.

Current persistence setup:

- MongoDB collections are initialized from `app/core/database.py`
- Receipts are stored in the `receipts` collection
- Chat history is stored in the `chat_messages` collection
