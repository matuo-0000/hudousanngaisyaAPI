import json
import subprocess
import sys

from django.conf import settings
from django.utils.crypto import constant_time_compare
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import Company
from .normalizers import normalize_license_number


def _json_body(request):
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return None


def _api_key_is_valid(request):
    expected = getattr(settings, "TAKKEN_API_KEY", "")
    provided = request.headers.get("X-API-Key", "")
    return bool(expected and provided and constant_time_compare(provided, expected))


def _require_api_key(request):
    if _api_key_is_valid(request):
        return None
    return JsonResponse({"error": "Invalid API key."}, status=401)


def _company_to_dict(company):
    return {
        "id": company.id,
        "license_authority": company.license_authority,
        "license_number": company.license_number,
        "company_name": company.company_name,
        "representative": company.representative,
        "office": company.office,
        "location": company.location,
        "detail_id": company.detail_id,
        "updated_at": company.updated_at.isoformat() if company.updated_at else None,
    }


@csrf_exempt
@require_POST
def license_exists(request):
    api_key_error = _require_api_key(request)
    if api_key_error:
        return api_key_error

    body = _json_body(request)
    if body is None:
        return JsonResponse({"error": "Invalid JSON."}, status=400)

    license_number = body.get("license_number") or body.get("takken_number") or body.get("宅建番号")
    if not license_number:
        return JsonResponse({"error": "license_number is required."}, status=400)

    normalized = normalize_license_number(license_number)
    query = Q(normalized_license_number=normalized) | Q(detail_id=normalized)

    if normalized.isdigit():
        padded = normalized.zfill(6)
        query |= Q(normalized_license_number__contains=f"第{padded}号")
        query |= Q(detail_id__endswith=padded)

    license_authority = body.get("license_authority") or body.get("免許行政庁")
    queryset = Company.objects.filter(query)
    if license_authority:
        queryset = queryset.filter(license_authority=str(license_authority).strip())

    results = [_company_to_dict(company) for company in queryset.order_by("license_authority", "license_number", "id")]
    return JsonResponse(
        {
            "exists": bool(results),
            "count": len(results),
            "results": results,
        },
        json_dumps_params={"ensure_ascii": False},
    )


@csrf_exempt
@require_POST
def start_update(request):
    body = _json_body(request)
    if body is None:
        return JsonResponse({"error": "Invalid JSON."}, status=400)

    token = getattr(settings, "TAKKEN_UPDATE_TOKEN", "")
    if token and body.get("token") != token:
        return JsonResponse({"error": "Invalid token."}, status=403)

    subprocess.Popen(
        [sys.executable, "manage.py", "update_takken"],
        cwd=settings.BASE_DIR,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return JsonResponse({"started": True})
