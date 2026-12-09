import logging
import requests
from flask import Response, request, Blueprint
from datetime import datetime
from utils.openid_integration import authorization_helper
from handlers.nexus import HJAELPEMIDDEL_HANDLERS
from utils.config import AIRFLOW_API_URL, AIRFLOW_API_USER, AIRFLOW_API_PASSWORD, HJAELPEMIDDEL_DAG_ID
from utils.utils import danish_to_ascii

logger = logging.getLogger(__name__)
nexus_bp = Blueprint('nexus', __name__, url_prefix='/nexus')


def _trigger_hjaelpemiddel_dag():
    if not all((AIRFLOW_API_URL, AIRFLOW_API_USER, AIRFLOW_API_PASSWORD)):
        raise ValueError("Airflow API configuration is missing")
    response = requests.post(
        f"{AIRFLOW_API_URL.rstrip('/')}/api/v1/dags/{HJAELPEMIDDEL_DAG_ID}/dagRuns",
        auth=(AIRFLOW_API_USER, AIRFLOW_API_PASSWORD),
        json={"conf": {"source": "external-api"}},
        timeout=30,
    )
    response.raise_for_status()


@nexus_bp.post('/hjaelpemiddel')
@authorization_helper.authorization
def post_hjaelpemiddel_to_db():
    if not request.is_json:
        return Response('Request body must be JSON', status=400)

    data = request.get_json()
    required_keys = {
        "formData",
        "attachments",
        "cpr",
        "formName",
        "deviceName1",
        "deviceName2",
        "newRenewal",
        "reason",
        "contactName1",
        "contactName2",
        "contactPhone1",
        "contactPhone2",
        "type1",
        "type2",
        "canCollectData",
        "date",
        "forAnother",
        "relation",
        "receiptData",
        "otherRelation"
    }
    missing_keys = sorted(required_keys - set(data or {}))
    if missing_keys:
        return Response(f"Missing required keys: {', '.join(missing_keys)}", status=400)

    try:
        datetime.fromisoformat(data["date"].replace("Z", "+00:00")).date()
    except (AttributeError, TypeError, ValueError):
        return Response('Invalid date format; expected ISO 8601 date or datetime', status=400)

    # When xFlow attaches a 'blanket' to an email it replaces spaces with underscores and removes hyphens, as well as transforms Danish characters. So the pattern is matched here.
    form_name = danish_to_ascii(data['formName'].strip(" ").replace(" ", "_").replace("-", "")).lower()

    # NOTE: for testing - TODO: remove
    if "kopi" in form_name and "test" in form_name:
        if data.get("cpr") != "111131-1112":
            return Response("Invalid CPR for test copy", status=400)

    if form_name not in HJAELPEMIDDEL_HANDLERS:
        return Response(f"Form name '{form_name}' is not allowed", status=400)
    else:
        is_added_to_db = HJAELPEMIDDEL_HANDLERS[form_name](data)
        if not is_added_to_db:
            return Response(f"Failed to add form '{form_name}' to the database", status=500)
        try:
            _trigger_hjaelpemiddel_dag()
        except (ValueError, requests.RequestException):
            logger.exception("Form saved to database but failed to trigger Airflow DAG")
        return Response(f"Form '{form_name}' successfully added to the database", status=200)
