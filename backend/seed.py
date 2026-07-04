import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.models.user import User
from app.models.project import Project
from app.core.config import settings
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password):
    return pwd_context.hash(password)

async def main():
    engine = create_async_engine(settings.DATABASE_URL, echo=True)
    AsyncSessionLocal = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with AsyncSessionLocal() as session:
        # Create default user
        admin = User(
            email="admin@autolab.dev",
            hashed_password=get_password_hash("Aut0L@bD3m0!")
        )
        session.add(admin)
        await session.commit()
        await session.refresh(admin)

        # Create default project
        demo_project = Project(
            name="Demo Discovery Campaign",
            owner_id=admin.id
        )
        session.add(demo_project)
        await session.commit()

        print("*" * 50)
        print("Seed complete.")
        print("Login with admin@autolab.dev / Aut0L@bD3m0!")
        print("*" * 50)

if __name__ == "__main__":
    asyncio.run(main())
