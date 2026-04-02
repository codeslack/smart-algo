from sqlalchemy.orm import Session
from app.models.user import User, BrokerAccount, Subscription
from app.websocket_proxy.broker_factory import get_broker


def get_user_broker_session(user_id: int, db: Session):
    """
    Given a user_id, find their broker account and subscriptions,
    then return a connected broker adapter ready to use.
    """
    # Lookup broker account
    broker_account = db.query(BrokerAccount).filter_by(user_id=user_id).first()
    if not broker_account:
        raise Exception(f"No broker account found for user_id={user_id}")

    # Instantiate broker adapter
    broker = get_broker(broker_account.broker_name.value, config=broker_account.credentials)
    broker.connect()

    # Auto-subscribe to default symbols
    subs = db.query(Subscription).filter_by(broker_account_id=broker_account.id).all()
    for s in subs:
        broker.subscribe([s.token])

    return broker
