from fastapi import APIRouter

router = APIRouter(tags=["Santé"])


@router.get("/health")
def health():
    """Route ultra-légère (aucun accès BDD) : sert à réveiller Render et au monitoring."""
    return {"status": "ok"}
