from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, RefreshRequest, UserInfo
from app.services.auth_service import AuthService
from app.api.deps import get_current_user
from app.models.user import User

router = APIRouter()


@router.post("/login", summary="用户登录")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    service = AuthService(db)
    result = service.authenticate(req.username, req.password)
    return {"data": result}


@router.post("/register", summary="用户注册")
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    if req.password != req.confirm_password:
        from app.core.exceptions import ValidationException
        raise ValidationException("两次密码不一致")

    service = AuthService(db)
    result = service.register(req.username, req.password, req.real_name, req.role)
    return {"data": result}


@router.post("/refresh", summary="刷新令牌")
def refresh(req: RefreshRequest, db: Session = Depends(get_db)):
    service = AuthService(db)
    result = service.refresh_token(req.refresh_token)
    return {"data": result}


@router.get("/me", summary="获取当前用户信息")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "data": UserInfo(
            user_id=current_user.user_id,
            username=current_user.username,
            real_name=current_user.real_name or "",
            role=current_user.role or "user",
        )
    }
