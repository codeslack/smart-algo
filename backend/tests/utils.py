# filepath: tests/utils.py

from app.models.user import User, RoleEnum
from app.core.security import hash_password

async def create_test_user(
    session,
    username: str = "user",
    email: str = "user@example.com",
    password: str = "secret",
    role: RoleEnum = RoleEnum.user,
) -> User:
    """
    Factory helper to create and persist a test user with hashed password.
    Returns the created User instance.
    """
    user = User(
        username=username,
        email=email,
        password=hash_password(password),
        role=role,
    )
    session.add(user)
    await session.commit()
    return user
