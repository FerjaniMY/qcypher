"""Public submission endpoint. Inbox reads require Azure Storage authorization."""
from datetime import datetime, timezone
import json
import os
import re
from urllib.parse import parse_qs
from uuid import UUID, uuid4

import azure.functions as func
from azure.core.exceptions import ResourceExistsError, AzureError
from azure.data.tables import TableClient
from azure.identity import ManagedIdentityCredential


app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)
ORIGINS = {"https://qcipher.de", "https://www.qcipher.de"}
ROLES = {"partner", "candidate", "investor", "customer"}
FIELDS = {"role", "name", "email", "message", "language", "website", "request_id"}
EMAIL = re.compile(r"[^@\s\x00-\x1f]+@[^@\s\x00-\x1f]+")
MAX_BYTES = 48 * 1024
PARTITION = "contact"


def parse_submission(body):
    fields = parse_qs(body.decode(), keep_blank_values=True, strict_parsing=True,
                      max_num_fields=len(FIELDS), errors="strict")
    if fields.keys() - FIELDS or any(len(values) != 1 for values in fields.values()):
        raise ValueError("Unexpected input")
    values = {key: items[0].strip() for key, items in fields.items()}
    details = {
        "role": values["role"],
        "name": values.get("name", ""),
        "email": values["email"],
        "message": values["message"],
        "language": values["language"],
    }
    if (details["role"] not in ROLES or details["language"] not in {"en", "de"}
            or not EMAIL.fullmatch(details["email"]) or len(details["email"]) > 254
            or len(details["name"]) > 120 or not 1 <= len(details["message"]) <= 3000
            or "\x00" in details["name"] + details["message"] or values.get("website")):
        raise ValueError("Invalid input")
    request_id = str(UUID(values["request_id"])) if "request_id" in values else str(uuid4())
    return request_id, details


def save_request(request_id, details):
    with TableClient(endpoint=os.environ["QCIPHER_TABLE_ENDPOINT"], table_name="requests",
                     credential=ManagedIdentityCredential()) as inbox:
        entity = {"PartitionKey": PARTITION, "RowKey": request_id,
                  "received_utc": datetime.now(timezone.utc), **details}
        try:
            inbox.create_entity(entity)
        except ResourceExistsError:
            saved = inbox.get_entity(PARTITION, request_id)
            return 200 if all(saved.get(key) == value for key, value in details.items()) else 409
    return 201


def response(req, status, language):
    received = status in (200, 201)
    headers = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
    if "application/json" in req.headers.get("Accept", ""):
        return func.HttpResponse(json.dumps({"received": received}), status_code=status,
                                 headers=headers, mimetype="application/json")
    de = language == "de"
    title = ("Anfrage eingegangen" if de else "Request received") if received else (
        "Anfrage nicht bestätigt" if de else "Request not confirmed")
    page = "index_de.html" if de else ""
    back = "Zurück zu QCipher" if de else "Back to QCipher"
    html = (f'<!doctype html><html lang="{language}"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{title} | QCipher</title>'
            '<link rel="stylesheet" href="https://qcipher.de/assets/research.css">'
            f'<main class="page-width"><h1>{title}</h1>'
            f'<a href="https://qcipher.de/{page}#contact">{back}</a></main></html>')
    return func.HttpResponse(html, status_code=status, headers=headers, mimetype="text/html")


@app.route(route="requests", methods=["POST"])
def submit_request(req: func.HttpRequest) -> func.HttpResponse:
    language = req.params.get("language")
    if language not in {"en", "de"}:
        language = "de" if req.headers.get("Accept-Language", "").lower().startswith("de") else "en"
    if req.headers.get("Origin") not in ORIGINS:
        return response(req, 403, language)
    if req.headers.get("Content-Type", "").split(";", 1)[0].lower().strip() != "application/x-www-form-urlencoded":
        return response(req, 415, language)
    body = req.get_body()
    if len(body) > MAX_BYTES:
        return response(req, 413, language)
    try:
        request_id, details = parse_submission(body)
    except (ValueError, KeyError):
        return response(req, 400, language)
    try:
        status = save_request(request_id, details)
    except (AzureError, KeyError):
        status = 503
    return response(req, status, details["language"])
