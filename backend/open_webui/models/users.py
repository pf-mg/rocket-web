import time
from typing import Optional

from open_webui.internal.db import Base, JSONField, get_db


from open_webui.models.chats import Chats
from open_webui.models.groups import Groups
from open_webui.utils.rocket_revocation import send_revocation


from pydantic import BaseModel, ConfigDict
from sqlalchemy import BigInteger, Column, String, Text, or_

####################
# User DB Schema
####################


class User(Base):
    __tablename__ = "user"

    id = Column(String, primary_key=True)
    name = Column(String)
    email = Column(String)
    role = Column(String)
    profile_image_url = Column(Text)

    last_active_at = Column(BigInteger)
    updated_at = Column(BigInteger)
    created_at = Column(BigInteger)

    # The legacy clear-text `api_key` column is intentionally not mapped any more.
    # It stays in the database until the migration of task 15.1 drops it.
    api_key_hash = Column(String, nullable=True, unique=True)
    api_key_hint = Column(String, nullable=True)
    api_key_created_at = Column(BigInteger, nullable=True)
    api_key_expires_at = Column(BigInteger, nullable=True)
    api_key_last_used_at = Column(BigInteger, nullable=True)

    settings = Column(JSONField, nullable=True)
    info = Column(JSONField, nullable=True)

    oauth_sub = Column(Text, unique=True)


class UserSettings(BaseModel):
    ui: Optional[dict] = {}
    model_config = ConfigDict(extra="allow")
    pass


class UserModel(BaseModel):
    id: str
    name: str
    email: str
    role: str = "pending"
    profile_image_url: str

    last_active_at: int  # timestamp in epoch
    updated_at: int  # timestamp in epoch
    created_at: int  # timestamp in epoch

    settings: Optional[UserSettings] = None
    info: Optional[dict] = None

    oauth_sub: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


####################
# Forms
####################


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    role: str
    profile_image_url: str


class UserNameResponse(BaseModel):
    id: str
    name: str
    role: str
    profile_image_url: str


class UserRoleUpdateForm(BaseModel):
    id: str
    role: str


class UserUpdateForm(BaseModel):
    name: str
    email: str
    profile_image_url: str
    password: Optional[str] = None


class UsersTable:
    def insert_new_user(
        self,
        id: str,
        name: str,
        email: str,
        profile_image_url: str = "/user.png",
        role: str = "pending",
        oauth_sub: Optional[str] = None,
    ) -> Optional[UserModel]:
        with get_db() as db:
            user = UserModel(
                **{
                    "id": id,
                    "name": name,
                    "email": email,
                    "role": role,
                    "profile_image_url": profile_image_url,
                    "last_active_at": int(time.time()),
                    "created_at": int(time.time()),
                    "updated_at": int(time.time()),
                    "oauth_sub": oauth_sub,
                }
            )
            result = User(**user.model_dump())
            db.add(result)
            db.commit()
            db.refresh(result)
            if result:
                return user
            else:
                return None

    def get_user_by_id(self, id: str) -> Optional[UserModel]:
        try:
            with get_db() as db:
                user = db.query(User).filter_by(id=id).first()
                return UserModel.model_validate(user)
        except Exception:
            return None

    def get_user_by_api_key_hash(self, key_hash: str) -> Optional[UserModel]:
        """Exact match on the unique `api_key_hash` index (Requirement 7.4)."""
        if not key_hash:
            return None
        try:
            with get_db() as db:
                user = db.query(User).filter_by(api_key_hash=key_hash).first()
                return UserModel.model_validate(user)
        except Exception:
            return None

    def get_user_by_api_key_hash_with_expiry(
        self, key_hash: str
    ) -> Optional[tuple[UserModel, Optional[int]]]:
        """Like `get_user_by_api_key_hash`, plus the key expiry in Unix seconds.

        The expiry is returned beside the model because `UserModel` never carries
        key data (Requirement 7.6).
        """
        if not key_hash:
            return None
        try:
            with get_db() as db:
                user = db.query(User).filter_by(api_key_hash=key_hash).first()
                if user is None:
                    return None
                return UserModel.model_validate(user), user.api_key_expires_at
        except Exception:
            return None

    def touch_api_key_last_used(self, id: str, now: Optional[int] = None) -> bool:
        """Set `api_key_last_used_at`, at most once per 60 s per user (Requirement 8.6).

        The throttle is part of the UPDATE condition, so concurrent requests
        cannot write twice inside the window. Returns True when a write happened.
        """
        from open_webui.utils.auth import API_KEY_LAST_USED_INTERVAL_SECONDS

        now = int(time.time()) if now is None else now
        try:
            with get_db() as db:
                result = (
                    db.query(User)
                    .filter(
                        User.id == id,
                        User.api_key_hash.isnot(None),
                        or_(
                            User.api_key_last_used_at.is_(None),
                            User.api_key_last_used_at
                            <= now - API_KEY_LAST_USED_INTERVAL_SECONDS,
                        ),
                    )
                    .update({"api_key_last_used_at": now})
                )
                db.commit()
                return result == 1
        except Exception:
            return False

    def get_user_by_email(self, email: str) -> Optional[UserModel]:
        try:
            with get_db() as db:
                user = db.query(User).filter_by(email=email).first()
                return UserModel.model_validate(user)
        except Exception:
            return None

    def get_user_by_oauth_sub(self, sub: str) -> Optional[UserModel]:
        try:
            with get_db() as db:
                user = db.query(User).filter_by(oauth_sub=sub).first()
                return UserModel.model_validate(user)
        except Exception:
            return None

    def get_users(
        self, skip: Optional[int] = None, limit: Optional[int] = None
    ) -> list[UserModel]:
        with get_db() as db:

            query = db.query(User).order_by(User.created_at.desc())

            if skip:
                query = query.offset(skip)
            if limit:
                query = query.limit(limit)

            users = query.all()

            return [UserModel.model_validate(user) for user in users]

    def get_users_by_user_ids(self, user_ids: list[str]) -> list[UserModel]:
        with get_db() as db:
            users = db.query(User).filter(User.id.in_(user_ids)).all()
            return [UserModel.model_validate(user) for user in users]

    def get_num_users(self) -> Optional[int]:
        with get_db() as db:
            return db.query(User).count()

    def get_first_user(self) -> UserModel:
        try:
            with get_db() as db:
                user = db.query(User).order_by(User.created_at).first()
                return UserModel.model_validate(user)
        except Exception:
            return None

    def get_user_webhook_url_by_id(self, id: str) -> Optional[str]:
        try:
            with get_db() as db:
                user = db.query(User).filter_by(id=id).first()

                if user.settings is None:
                    return None
                else:
                    return (
                        user.settings.get("ui", {})
                        .get("notifications", {})
                        .get("webhook_url", None)
                    )
        except Exception:
            return None

    def update_user_role_by_id(self, id: str, role: str) -> Optional[UserModel]:
        try:
            with get_db() as db:
                db.query(User).filter_by(id=id).update({"role": role})
                db.commit()
                user = db.query(User).filter_by(id=id).first()
                result = UserModel.model_validate(user)
            if role == "pending":
                send_revocation(id)
            return result
        except Exception:
            return None

    def update_user_profile_image_url_by_id(
        self, id: str, profile_image_url: str
    ) -> Optional[UserModel]:
        try:
            with get_db() as db:
                db.query(User).filter_by(id=id).update(
                    {"profile_image_url": profile_image_url}
                )
                db.commit()

                user = db.query(User).filter_by(id=id).first()
                return UserModel.model_validate(user)
        except Exception:
            return None

    def update_user_last_active_by_id(self, id: str) -> Optional[UserModel]:
        try:
            with get_db() as db:
                db.query(User).filter_by(id=id).update(
                    {"last_active_at": int(time.time())}
                )
                db.commit()

                user = db.query(User).filter_by(id=id).first()
                return UserModel.model_validate(user)
        except Exception:
            return None

    def update_user_oauth_sub_by_id(
        self, id: str, oauth_sub: str
    ) -> Optional[UserModel]:
        try:
            with get_db() as db:
                db.query(User).filter_by(id=id).update({"oauth_sub": oauth_sub})
                db.commit()

                user = db.query(User).filter_by(id=id).first()
                return UserModel.model_validate(user)
        except Exception:
            return None

    def update_user_by_id(self, id: str, updated: dict) -> Optional[UserModel]:
        try:
            with get_db() as db:
                db.query(User).filter_by(id=id).update(updated)
                db.commit()

                user = db.query(User).filter_by(id=id).first()
                result = UserModel.model_validate(user)
            if updated.get("role") == "pending":
                send_revocation(id)
            return result
        except Exception:
            return None

    def update_user_settings_by_id(self, id: str, updated: dict) -> Optional[UserModel]:
        try:
            with get_db() as db:
                user_settings = db.query(User).filter_by(id=id).first().settings

                if user_settings is None:
                    user_settings = {}

                user_settings.update(updated)

                db.query(User).filter_by(id=id).update({"settings": user_settings})
                db.commit()

                user = db.query(User).filter_by(id=id).first()
                return UserModel.model_validate(user)
        except Exception:
            return None

    def delete_user_by_id(self, id: str) -> bool:
        try:
            # Remove User from Groups
            Groups.remove_user_from_all_groups(id)

            # Delete User Chats
            result = Chats.delete_chats_by_user_id(id)
            if result:
                with get_db() as db:
                    # Delete User
                    db.query(User).filter_by(id=id).delete()
                    db.commit()

                send_revocation(id)
                return True
            else:
                return False
        except Exception:
            return False

    def set_api_key(
        self,
        id: str,
        key: str,
        expires_at: Optional[int] = None,
        created_at: Optional[int] = None,
    ) -> bool:
        """Store the hash, hint and metadata of a key, replacing any previous key.

        Replacement is one UPDATE statement, so the old key stops matching at the
        same instant the new one starts (Requirement 8.2). The key itself is never
        stored (Requirement 7.1). Callers compute `expires_at` with
        `compute_expiry` from `open_webui.utils.auth`.
        """
        # Imported here because utils.auth imports this module.
        from open_webui.utils.auth import api_key_hint, hash_api_key

        try:
            with get_db() as db:
                result = (
                    db.query(User)
                    .filter_by(id=id)
                    .update(
                        {
                            "api_key_hash": hash_api_key(key),
                            "api_key_hint": api_key_hint(key),
                            "api_key_created_at": (
                                created_at
                                if created_at is not None
                                else int(time.time())
                            ),
                            "api_key_expires_at": expires_at,
                            "api_key_last_used_at": None,
                        }
                    )
                )
                db.commit()
            if result == 1:
                send_revocation(id)
            return result == 1
        except Exception:
            return False

    def clear_api_key(self, id: str) -> bool:
        """Remove the hash, hint and metadata of the user key (Requirement 8.8)."""
        try:
            with get_db() as db:
                result = (
                    db.query(User)
                    .filter_by(id=id)
                    .update(
                        {
                            "api_key_hash": None,
                            "api_key_hint": None,
                            "api_key_created_at": None,
                            "api_key_expires_at": None,
                            "api_key_last_used_at": None,
                        }
                    )
                )
                db.commit()
            if result == 1:
                send_revocation(id)
            return result == 1
        except Exception:
            return False

    def get_api_key_info(self, id: str) -> Optional[dict]:
        """Hint and metadata of the user key, or None when the user has no key.

        Never includes the key or its hash (Requirements 7.3 and 7.6).
        """
        try:
            with get_db() as db:
                user = db.query(User).filter_by(id=id).first()
                if user is None or user.api_key_hash is None:
                    return None
                return {
                    "api_key_hint": user.api_key_hint,
                    "created_at": user.api_key_created_at,
                    "expires_at": user.api_key_expires_at,
                    "last_used_at": user.api_key_last_used_at,
                }
        except Exception:
            return None

    def get_valid_user_ids(self, user_ids: list[str]) -> list[str]:
        with get_db() as db:
            users = db.query(User).filter(User.id.in_(user_ids)).all()
            return [user.id for user in users]


Users = UsersTable()
