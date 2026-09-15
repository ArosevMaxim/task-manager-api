from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category
from app.schemas.category import CategoryCreate


async def get_categories(db: AsyncSession, user_id: int) -> list[Category]:
    result = await db.execute(
        select(Category).where(Category.user_id == user_id).order_by(Category.name)
    )
    return list(result.scalars().all())


async def get_category(
    db: AsyncSession, category_id: int, user_id: int
) -> Category | None:
    result = await db.execute(
        select(Category).where(
            Category.id == category_id, Category.user_id == user_id
        )
    )
    return result.scalar_one_or_none()


async def create_category(
    db: AsyncSession, category_in: CategoryCreate, user_id: int
) -> Category:
    category = Category(name=category_in.name, user_id=user_id)
    db.add(category)
    await db.commit()
    await db.refresh(category)
    return category


async def delete_category(db: AsyncSession, category: Category) -> None:
    await db.delete(category)
    await db.commit()