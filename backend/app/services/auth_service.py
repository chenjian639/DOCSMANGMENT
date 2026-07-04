from sqlalchemy.orm import Session
from app.models.user import User
from app.core.security import verify_password, hash_password, create_access_token, create_refresh_token, decode_token
from app.core.exceptions import UnauthorizedException, ConflictException, ValidationException
from app.repositories.base import BaseRepository


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.user_repo = BaseRepository(User, db)

    def authenticate(self, username: str, password: str) -> dict:
        user = self.db.query(User).filter(User.username == username, User.status == 1).first()
        if not user or not verify_password(password, user.password):
            raise UnauthorizedException("用户名或密码错误")

        access_token = create_access_token({"sub": str(user.user_id), "username": user.username, "role": user.role})
        refresh_token = create_refresh_token({"sub": str(user.user_id)})

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": {"user_id": user.user_id, "username": user.username, "real_name": user.real_name or "", "role": user.role},
        }

    def register(self, username: str, password: str, real_name: str = "", role: str = "user") -> dict:
        existing = self.db.query(User).filter(User.username == username).first()
        if existing:
            raise ConflictException("用户名已存在")

        if len(password) < 6:
            raise ValidationException("密码长度不能少于6位")

        hashed = hash_password(password)
        user = User(username=username, password=hashed, real_name=real_name or username, role=role, status=1)
        self.db.add(user)
        self.db.flush()

        access_token = create_access_token({"sub": str(user.user_id), "username": user.username, "role": user.role})
        refresh_token = create_refresh_token({"sub": str(user.user_id)})

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": {"user_id": user.user_id, "username": user.username, "real_name": user.real_name or "", "role": user.role},
        }

    def refresh_token(self, refresh_token: str) -> dict:
        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise UnauthorizedException("无效的刷新令牌")

        user_id = payload.get("sub")
        user = self.db.query(User).filter(User.user_id == int(user_id), User.status == 1).first()
        if not user:
            raise UnauthorizedException("用户不存在或已禁用")

        access_token = create_access_token({"sub": str(user.user_id), "username": user.username, "role": user.role})
        new_refresh = create_refresh_token({"sub": str(user.user_id)})

        return {
            "access_token": access_token,
            "refresh_token": new_refresh,
            "token_type": "bearer",
        }

    def get_current_user(self, user_id: int) -> User:
        user = self.db.query(User).filter(User.user_id == user_id, User.status == 1).first()
        if not user:
            raise UnauthorizedException("用户不存在或已禁用")
        return user
