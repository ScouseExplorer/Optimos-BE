from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import Session, sessionmaker
from app.core.config import settings

engine = create_engine(settings.DATABASE_URL, echo=False)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@event.listens_for(Session, "after_begin")
def restore_security_context(session, transaction, connection):
    context = session.info.get("security_context")
    if context and connection.dialect.name == "postgresql":
        user_id, is_admin = context
        connection.execute(
            text("SELECT set_config('app.current_user_id', :user_id, true), "
                 "set_config('app.current_user_is_admin', :is_admin, true)"),
            {"user_id": str(user_id), "is_admin": "true" if is_admin else "false"},
        )


def get_db():
    """Dependency to get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
