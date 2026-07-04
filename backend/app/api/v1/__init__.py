from fastapi import APIRouter

router = APIRouter()


from app.api.v1.auth import router as auth_router
from app.api.v1.documents import router as documents_router
from app.api.v1.collections import router as collections_router
from app.api.v1.categories import router as categories_router
from app.api.v1.sources import router as sources_router
from app.api.v1.organizations import router as organizations_router
from app.api.v1.authors import router as authors_router
from app.api.v1.annotations import router as annotations_router
from app.api.v1.images import router as images_router
from app.api.v1.stats import router as stats_router
from app.api.v1.bulk_import import router as bulk_import_router
from app.api.v1.comments import router as comments_router

router.include_router(comments_router, prefix="", tags=["评论"])
router.include_router(auth_router, prefix="/auth", tags=["认证"])
router.include_router(documents_router, prefix="/documents", tags=["文书"])
router.include_router(collections_router, prefix="/collections", tags=["收藏"])
router.include_router(categories_router, prefix="/categories", tags=["类别"])
router.include_router(sources_router, prefix="/sources", tags=["来源"])
router.include_router(organizations_router, prefix="/organizations", tags=["机构"])
router.include_router(authors_router, prefix="/documents/{document_id}/authors", tags=["作者"])
router.include_router(annotations_router, prefix="/documents/{document_id}/annotations", tags=["注释"])
router.include_router(images_router, prefix="/documents/{document_id}/images", tags=["图片"])
router.include_router(stats_router, prefix="/stats", tags=["统计"])
router.include_router(bulk_import_router, prefix="/bulk-import", tags=["批量导入"])
