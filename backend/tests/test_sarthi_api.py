"""Comprehensive Pytest integration suite for SARTHI AI backend."""

import io
import os
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _make_sample_road_image_bytes() -> bytes:
    """Create a valid synthetic road surface JPEG in memory for upload/inference testing."""
    img = np.full((320, 480, 3), 85, dtype=np.uint8)
    # Draw asphalt lane lines and dark patch
    cv2.line(img, (240, 0), (240, 320), (220, 220, 220), 4)
    cv2.circle(img, (180, 170), 35, (30, 30, 30), -1)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    return buf.tobytes()


def test_health_and_system_status(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["database"]["healthy"] is True

    sys_resp = client.get("/api/v1/system/status")
    assert sys_resp.status_code == 200
    assert "yolo" in sys_resp.json()
    assert "mongodb" in sys_resp.json()


def test_registration_login_and_auth_guards(client):
    # Register new citizen
    unique_email = f"pytest_citizen_{os.getpid()}@sarthi.ai"
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Pytest Citizen",
            "email": unique_email,
            "password": "Password123!",
            "phone": "+91-9000000001",
            "ward_or_city": "Bengaluru",
        },
    )
    assert reg.status_code in (200, 201)
    token = reg.json()["access_token"]
    assert token

    # Duplicate email should fail
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Duplicate Citizen",
            "email": unique_email,
            "password": "Password123!",
        },
    )
    assert dup.status_code == 400

    # Citizen cannot log into municipal portal
    wrong_role = client.post(
        "/api/v1/auth/login",
        json={"email": unique_email, "password": "Password123!", "expected_role": "municipal"},
    )
    assert wrong_role.status_code == 403

    # Unauthenticated access rejected
    unauth = client.get("/api/v1/auth/me")
    assert unauth.status_code == 401

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["role"] == "citizen"


def test_full_citizen_and_municipal_workflow(client):
    # Login seeded citizen and municipal accounts
    cit_login = client.post(
        "/api/v1/auth/login",
        json={"email": "citizen@sarthi.ai", "password": "Citizen@123", "expected_role": "citizen"},
    )
    assert cit_login.status_code == 200
    cit_headers = {"Authorization": f"Bearer {cit_login.json()['access_token']}"}

    muni_login = client.post(
        "/api/v1/auth/login",
        json={"email": "municipal@sarthi.ai", "password": "Municipal@123", "expected_role": "municipal"},
    )
    assert muni_login.status_code == 200
    muni_headers = {"Authorization": f"Bearer {muni_login.json()['access_token']}"}

    # 1. Invalid image upload rejected
    bad_upload = client.post(
        "/api/v1/detect",
        files={"file": ("broken.jpg", b"not-an-image", "image/jpeg")},
        headers=cit_headers,
    )
    assert bad_upload.status_code == 400

    # 2. Valid image upload & YOLO inference
    img_bytes = _make_sample_road_image_bytes()
    det_resp = client.post(
        "/api/v1/detect",
        files={"file": ("road_test.jpg", io.BytesIO(img_bytes), "image/jpeg")},
        headers=cit_headers,
    )
    assert det_resp.status_code == 200
    det_data = det_resp.json()
    assert det_data["detection_id"]
    assert det_data["image_width"] == 480
    assert det_data["image_height"] == 320
    assert det_data["raw_image_url"].startswith("/uploads/raw/")
    assert det_data["annotated_image_url"].startswith("/uploads/annotated/")

    # 3. Citizen submits report linked to detection
    rep_resp = client.post(
        "/api/v1/reports",
        json={
            "title": "Pytest Road Pothole Report",
            "description": "Automated integration test report with real image scan.",
            "damage_category": "D40 - Pothole",
            "severity": "High",
            "latitude": 12.9716,
            "longitude": 77.5946,
            "address": "MG Road Test Junction",
            "ward": "Ward 111",
            "detection_id": det_data["detection_id"],
        },
        headers=cit_headers,
    )
    assert rep_resp.status_code == 201
    report = rep_resp.json()
    report_id = report["id"]
    assert report["status"] == "Pending"
    assert len(report["images"]) == 2

    # 4. Citizen retrieves own reports & report detail
    my_reps = client.get("/api/v1/reports/my", headers=cit_headers)
    assert my_reps.status_code == 200
    assert any(r["id"] == report_id for r in my_reps.json())

    # 5. Citizen CANNOT perform municipal actions
    forbidden_status = client.patch(
        f"/api/v1/reports/{report_id}/status",
        json={"status": "Resolved"},
        headers=cit_headers,
    )
    assert forbidden_status.status_code == 403

    forbidden_note = client.post(
        f"/api/v1/reports/{report_id}/notes",
        json={"note": "Unauthorized note"},
        headers=cit_headers,
    )
    assert forbidden_note.status_code == 403

    # 6. Municipal authority updates status & adds public + internal notes
    upd = client.patch(
        f"/api/v1/reports/{report_id}/status",
        json={"status": "In Progress", "comment": "Crew assigned in test"},
        headers=muni_headers,
    )
    assert upd.status_code == 200
    assert upd.json()["status"] == "In Progress"

    note_pub = client.post(
        f"/api/v1/reports/{report_id}/notes",
        json={"note": "Public repair note", "is_internal": False},
        headers=muni_headers,
    )
    assert note_pub.status_code == 200

    note_priv = client.post(
        f"/api/v1/reports/{report_id}/notes",
        json={"note": "Internal contractor cost note", "is_internal": True},
        headers=muni_headers,
    )
    assert note_priv.status_code == 200

    # Citizen detail must hide internal note
    cit_detail = client.get(f"/api/v1/reports/{report_id}", headers=cit_headers)
    assert cit_detail.status_code == 200
    notes_seen_by_citizen = [n["note"] for n in cit_detail.json()["municipal_notes"]]
    assert "Public repair note" in notes_seen_by_citizen
    assert "Internal contractor cost note" not in notes_seen_by_citizen

    # 7. Map API
    map_resp = client.get("/api/v1/map/reports")
    assert map_resp.status_code == 200
    assert map_resp.json()["count"] >= 1

    # 8. Analytics API + ETL + PySpark
    ana = client.get("/api/v1/analytics/summary", headers=muni_headers)
    assert ana.status_code == 200
    assert ana.json()["total_reports"] >= 1
    assert "hotspot_clusters" in ana.json()

    etl = client.post("/api/v1/analytics/etl/run", headers=muni_headers)
    assert etl.status_code == 200
    assert etl.json()["cleaned_reports"] >= 1

    spark = client.post("/api/v1/analytics/spark/run", headers=muni_headers)
    assert spark.status_code == 200
    assert spark.json()["status"] == "completed"

    # 9. Chatbot & RAG
    chat = client.post(
        "/api/v1/chatbot/ask",
        json={"message": "What is D40 pothole repair guidance?"},
        headers=cit_headers,
    )
    assert chat.status_code == 200
    chat_data = chat.json()
    assert chat_data["session_id"]
    assert len(chat_data["sources"]) >= 1

    hist = client.get(f"/api/v1/chatbot/history/{chat_data['session_id']}", headers=cit_headers)
    assert hist.status_code == 200
    assert len(hist.json()["messages"]) >= 2

    # 10. PDF generation (individual report + analytics summary)
    pdf_rep = client.get(f"/api/v1/pdf/report/{report_id}", headers=cit_headers)
    assert pdf_rep.status_code == 200
    assert pdf_rep.headers["content-type"] == "application/pdf"
    assert pdf_rep.content[:4] == b"%PDF"

    pdf_ana = client.get("/api/v1/pdf/analytics", headers=muni_headers)
    assert pdf_ana.status_code == 200
    assert pdf_ana.headers["content-type"] == "application/pdf"
    assert pdf_ana.content[:4] == b"%PDF"

