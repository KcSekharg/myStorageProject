from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter(tags=["dashboards"])

_ROOT = Path(__file__).resolve().parents[3]
_WEB = Path(__file__).resolve().parents[1] / "web"


@router.get("/web/shared/{asset_name}")
def shared_static(asset_name: str):
    path = _WEB / "shared" / asset_name
    if not path.exists():
        return {"detail": "not found"}
    media = "text/css" if asset_name.endswith(".css") else "application/javascript"
    return FileResponse(path, media_type=media)


@router.get("/onboard/customer")
def customer_onboarding():
    return FileResponse(_WEB / "onboard" / "customer" / "index.html")


@router.get("/app/company")
def company_console():
    return FileResponse(_WEB / "app" / "company" / "index.html")


@router.get("/app/host")
def host_device_app():
    return FileResponse(_WEB / "app" / "host" / "index.html")


@router.get("/app/platform")
def platform_iot_console():
    return FileResponse(_WEB / "app" / "platform" / "index.html")


@router.get("/host")
def host_dashboard_legacy():
    return FileResponse(_WEB / "app" / "host" / "index.html")


@router.get("/customer")
def customer_dashboard_legacy():
    return FileResponse(_WEB / "app" / "company" / "index.html")


@router.get("/leadership")
def leadership_dashboard():
    return FileResponse(_WEB / "leadership" / "index.html")


@router.get("/legal/{doc_name}")
def legal_doc(doc_name: str):
    allowed = {
        "terms": _ROOT / "docs" / "legal" / "TERMS_OF_SERVICE.md",
        "privacy": _ROOT / "docs" / "legal" / "PRIVACY_POLICY.md",
        "host-agreement": _ROOT / "docs" / "legal" / "HOST_AGREEMENT.md",
        "customer-agreement": _ROOT / "docs" / "legal" / "CUSTOMER_AGREEMENT.md",
        "aup": _ROOT / "docs" / "legal" / "ACCEPTABLE_USE_POLICY.md",
    }
    path = allowed.get(doc_name)
    if not path or not path.exists():
        return {"detail": "not found"}
    return FileResponse(path, media_type="text/markdown")