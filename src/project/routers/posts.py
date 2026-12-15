from typing import Annotated
from ..schemas import *
from fastapi import Query, APIRouter, Request, HTTPException , status, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from .. import models
from ..database import Base,Engine, get_db

from ..auth import *
from ..utils import evaluate_flag


router= APIRouter()


def require_workspace(current_user: models.User) -> int:
    if current_user.workspace_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You must join or create a workspace first",
        )
    return current_user.workspace_id

## get_posts
@router.get("",  response_model=PaginatedPostsResponse)
async def get_posts(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    skip : Annotated[int, Query(ge=0)] = 0,
    limit : Annotated[int, Query(ge=1, le=100)] = 10,
    ):

    wk_id = require_workspace(current_user)

    count_result = await db.execute(select(func.count())
        .select_from(models.Post)
        .where(models.Post.workspace_id == wk_id)
    )
    total = count_result.scalar() or 0
    
    result = await db.execute(
        select(models.Post)
        .where(models.Post.workspace_id == wk_id)
        .options(selectinload(models.Post.author))
        .order_by(models.Post.date_posted.desc())
        .offset(skip)
        .limit(limit)
        )

    posts = result.scalars().all()
    has_more = skip + len(posts) < total
    return PaginatedPostsResponse(
        posts =[PostResponse.model_validate(post) for post in posts],
        total = total,
        skip = skip,
        limit = limit,
        has_more = has_more
        )


## create_post
@router.post(
    "",
    response_model=PostResponse,
    
    status_code=status.HTTP_201_CREATED,
)
async def create_post(post: PostCreate,current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    #user is verified by auth and passed as current_user
    wk_id = require_workspace(current_user)
    
    existing_post_key = await db.execute(
        select(models.Post).where(
            models.Post.workspace_id == wk_id,
            models.Post.key == post.key,
        )
    )
    if existing_post_key.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A feature flag with this key already exists in your workspace",
        )
    
    
    new_post = models.Post(
        key=post.key,
        description=post.description,
        rollout_percentage = post.rollout_percentage,
        is_enabled= post.is_enabled,
        user_id=current_user.id,
        workspace_id = wk_id,
    )
    
    db.add(new_post)
    await db.commit()
    await db.refresh(new_post, attribute_names=["author"])
    return new_post


## get_post
@router.get("/{post_id}", response_model=PostResponse)
async def get_post(post_id: int, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    
    wk_id = require_workspace(current_user)

    result = await db.execute(
        select(models.Post)
        .options(selectinload(models.Post.author))
        .where(
            models.Post.id == post_id,
            models.Post.workspace_id == wk_id,
        ),
    )
    post = result.scalars().first()
    
    if post:
        return post
    
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")


## update_post_full
@router.put("/{post_id}", response_model=PostResponse)
async def update_post_full(
    post_id: int,
    post_data: PostCreate,
    current_user : CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    wk_id = require_workspace(current_user)
    result = await db.execute( 
        select(models.Post)
        .where(
            models.Post.id == post_id,
            models.Post.workspace_id == wk_id,
            )
        )
    post = result.scalars().first()
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )
    if post.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to update this post",
        )
    
    if post_data.key != post.key:
        existing_post_key = await db.execute(
            select(models.Post).where(
                models.Post.workspace_id == wk_id,
                models.Post.key == post_data.key,
            )
        )
        if existing_post_key.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A feature flag with this key already exists in your workspace",
            )


    post.key=post_data.key
    post.description=post_data.description
    post.rollout_percentage = post_data.rollout_percentage
    post.is_enabled= post_data.is_enabled

    await db.commit()
    await db.refresh(post, attribute_names=["author"])
    return post


## update_post_partial
@router.patch("/{post_id}", response_model=PostResponse)
async def update_post_partial(
    post_id: int,
    current_user: CurrentUser,
    post_data: PostUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    wk_id = require_workspace(current_user)
    result = await db.execute(
        select(models.Post)
        .where(
            models.Post.id == post_id,
            models.Post.workspace_id == wk_id,
            ))
    post = result.scalars().first()
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )
    if post.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to update this post",
        )
    if post_data.key is not None and post_data.key != post.key:
        existing_post_key = await db.execute(
            select(models.Post).where(
                models.Post.workspace_id == wk_id,
                models.Post.key == post_data.key,
            )
        )
        if existing_post_key.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="A feature flag with this key already exists in your workspace",
            )

    update_data = post_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(post, field, value)

    await db.commit()
    await db.refresh(post, attribute_names=["author"])
    return post


## delete_post
@router.delete("/{post_id}",status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(post_id: int, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    wk_id = require_workspace(current_user)
    result = await db.execute(
        select(models.Post)
        .where(
            models.Post.id == post_id,
            models.Post.workspace_id == wk_id,
            ))
    post = result.scalars().first()
    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found",
        )
    if post.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to delete this post",
        )


    await db.delete(post)
    await db.commit()




## evaluate_flag
@router.get("/evaluate/{flag_key}", response_model=FlagEvaluationResponse)
async def evaluate_feature_flag(
    flag_key: str,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    user_id: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
):
    wk_id = require_workspace(current_user)

    result = await db.execute(
        select(models.Post).where(
            models.Post.workspace_id == wk_id,
            models.Post.key == flag_key,
        )
    )
    flag = result.scalars().first()
    if not flag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feature flag not found",
        )

    enabled, reason = evaluate_flag(
        flag_key=flag.key,
        is_enabled=flag.is_enabled,
        rollout_percentage=flag.rollout_percentage,
        user_identifier=user_id,
    )
    return FlagEvaluationResponse(
        key=flag.key,
        enabled=enabled,
        reason=reason,
    )