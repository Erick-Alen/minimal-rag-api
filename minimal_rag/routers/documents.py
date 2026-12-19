from fastapi import APIRouter

from minimal_rag.controllers.documents import query_document, search, upload_document

router = APIRouter()
router.add_api_route("/documents", upload_document, methods=["POST"])
router.add_api_route("/search", search, methods=["POST"])
router.add_api_route("/query", query_document, methods=["POST"])
