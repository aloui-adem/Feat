from typing import Annotated
from ..schemas import *
from fastapi import Query, APIRouter, Request, HTTPException , status, Depends
from sqlalchemy import select, func, delete, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from .. import models
from ..database import Base,Engine, get_db

from ..auth import *
from ..utils import generate_invite_code

router= APIRouter()

@router.post(
    "/create",
    response_model=WorkspaceResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_workspace(workspace: WorkspaceCreate, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    if current_user.workspace_id is not None:
        raise HTTPException(status_code=400, detail="User already belongs to a workspace")
    
    
    result = await db.execute(
        select(models.Workspace)
        .where(func.lower(models.Workspace.name) == workspace.name.lower()),
    )

    existing_workspace = result.scalars().first()
    if existing_workspace:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workspace name already exists",
        )
    
    
    new_invite_code = await generate_invite_code(db)
    new_workspace = models.Workspace(
        name= workspace.name,
        invite_code= new_invite_code,
    )
    
    db.add(new_workspace)
    await db.flush()

    current_user.workspace_id = new_workspace.id
    current_user.role = "admin"


    await db.commit()
    await db.refresh(new_workspace)
    return new_workspace



@router.post(
    "/join",
    response_model=Workspace,
    status_code=status.HTTP_201_CREATED,
)
async def join_workspace(code: WorkspaceJoin, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    
    if current_user.workspace_id is not None:
        raise HTTPException(status_code=400, detail="User already belongs to a workspace")
    
    result = await db.execute(
        select(models.Workspace)
        .where(models.Workspace.invite_code == code.invite_code.strip()),
    )
    existing_workspace = result.scalars().first()
    if not existing_workspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No Workspace found",
        )
    
    current_user.workspace_id = existing_workspace.id

    await db.commit()
    await db.refresh(existing_workspace)
    
    return existing_workspace

## get_post
@router.get("/{workspace_id}", response_model=WorkspaceResponse)
async def get_workspace_details(workspace_id: int,current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    if current_user.role  != "admin" or current_user.workspace_id != workspace_id:
        raise HTTPException(status_code=400, detail="You are not the admin to view the details of a workspacc")
    
    result = await db.execute(
        select(models.Workspace)
        .where(models.Workspace.id == workspace_id),
    )
    workspace = result.scalars().first()
    if workspace:
        return workspace
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")


## delete_workspace

@router.delete("/{workspace_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_workspace(workspace_id: int,current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    if workspace_id != current_user.workspace_id or current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to delete this room",
        )
    result = await db.execute(select(models.Workspace).where(models.Workspace.id == workspace_id))
    wspace = result.scalars().first()
    if not wspace:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace  not found",
        )
    
    # 1. Delete all posts/flags belonging to this workspace
    await db.execute(
        delete(models.Post).where(models.Post.workspace_id == workspace_id)
    )

    # 2. Detach all members (including current_user) and reset roles
    await db.execute(
        update(models.User)
        .where(models.User.workspace_id == workspace_id)
        .values(workspace_id=None, role="member")
    )

    # 3. Delete the workspace and commit everything atomically
    await db.delete(wspace)
    await db.commit()
    


@router.post(
    "/quit",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def quit_workspace(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if current_user.workspace_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You are not part of a workspace",
        )

    if current_user.role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins cannot quit a workspace; delete the workspace instead",
        )

    current_user.workspace_id = None
    await db.commit()

