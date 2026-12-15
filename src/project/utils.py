import random
import string
from . import models
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import hashlib

def generate(chars=string.ascii_uppercase + string.digits):
    return ''.join(random.choice(chars) for _ in range(10))

async def generate_invite_code(db: AsyncSession) -> str:
    test= False
    while(not test):
        code=generate()
        result = await db.execute(
            select(models.Workspace)
            .where(models.Workspace.invite_code == code)
        )
        existing_code = result.scalars().first()
        if not existing_code:
            test=True
    return code




def evaluate_flag(
    flag_key: str,
    is_enabled: bool,
    rollout_percentage: int,
    user_identifier: str | None = None,
) -> tuple[bool, str]:
    # 1. Master kill switch
    if not is_enabled:
        return False, "flag_disabled"

    # 2. Full or zero rollout shortcuts
    if rollout_percentage >= 100:
        return True, "rollout_100"
    if rollout_percentage <= 0:
        return False, "rollout_0"

    # 3. Gradual rollout requires a target identifier (e.g., end-user ID or email)
    if not user_identifier:
        return False, "missing_user_id"

    # 4. Deterministic SHA-256 bucket (0 to 99)
    raw = f"{flag_key}:{user_identifier}".encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    bucket = int(digest, 16) % 100

    if bucket < rollout_percentage:
        return True, "rollout_included"
    return False, "rollout_excluded"