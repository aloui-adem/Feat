from __future__ import annotations
#helps refrance Post in User Class before even creating Post Class
from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text,UniqueConstraint,Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base

from .image_utils import _get_s3_client
from .config import settings

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    
    image_file: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        default=None,
    )
    password_hash : Mapped[str] = mapped_column(String(200), nullable=False)

    posts: Mapped[list[Post]] = relationship(back_populates="author", cascade="all, delete-orphan")
    #one to many RL , an author has multiple posts  author.posts 
    
    ## User.reset_tokens relationship
    reset_tokens: Mapped[list[PasswordResetToken]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )

    @property
    def image_path(self) -> str:
        if self.image_file:
            s3_client = _get_s3_client()
            return s3_client.generate_presigned_url(
                "get_object",
                Params={
                    "Bucket": settings.s3_bucket_name,
                    "Key": f"profile_pics/{self.image_file}",
                },
                ExpiresIn=3600,
            )
        return "/static/profile_pics/default.jpg"

    workspace: Mapped[Workspace | None] = relationship(back_populates="users")

    workspace_id: Mapped[int | None] = mapped_column(
        ForeignKey("workspace.id"),
        nullable=True,
        index=True,

    )

    role: Mapped[str] = mapped_column(String(20), default="member", server_default="member", nullable=False)


class Post(Base):
    __tablename__ = "posts"
    __table_args__ = (
        UniqueConstraint("workspace_id", "key", name="uq_workspace_flag_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    key: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    rollout_percentage : Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_enabled : Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
        #indexing foreign keys so when we  search for posts in the db its much more optimized
    )
    date_posted: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
    )

    author: Mapped[User] = relationship(back_populates="posts")
    #many to one RL so we can use post.author
    
    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspace.id"),
        nullable=False,
        index=True,
    )


## PasswordResetToken model
class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
    )

    user: Mapped[User] = relationship(back_populates="reset_tokens")


class Workspace(Base):
    __tablename__ = "workspace"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)

    invite_code: Mapped[str] = mapped_column(String(10), unique=True, nullable=False)

    users: Mapped[list[User]] = relationship(back_populates="workspace")





