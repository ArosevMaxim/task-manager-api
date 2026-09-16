from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.crud.category import get_category
from app.crud.recurring import (
    create_rule,
    delete_rule,
    get_rule,
    get_rules,
    update_rule,
)
from app.models.user import User
from app.schemas.recurring import (
    RecurringRuleCreate,
    RecurringRuleRead,
    RecurringRuleUpdate,
)

router = APIRouter(prefix="/recurring", tags=["recurring"])


async def _check_category(
    db: AsyncSession, category_id: int | None, user_id: int
) -> None:
    if category_id is None:
        return
    if await get_category(db, category_id, user_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Category not found"
        )


@router.get("", response_model=list[RecurringRuleRead])
async def list_rules(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await get_rules(db, current_user.id)


@router.post("", response_model=RecurringRuleRead, status_code=status.HTTP_201_CREATED)
async def add_rule(
    rule_in: RecurringRuleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await _check_category(db, rule_in.category_id, current_user.id)
    return await create_rule(db, rule_in, current_user.id)


@router.patch("/{rule_id}", response_model=RecurringRuleRead)
async def edit_rule(
    rule_id: int,
    rule_in: RecurringRuleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rule = await get_rule(db, rule_id, current_user.id)
    if rule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found"
        )
    await _check_category(db, rule_in.category_id, current_user.id)
    return await update_rule(db, rule, rule_in)


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_rule(
    rule_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rule = await get_rule(db, rule_id, current_user.id)
    if rule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found"
        )
    await delete_rule(db, rule)
