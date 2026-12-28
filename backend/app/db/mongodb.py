from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
import json
import uuid

from pymongo import MongoClient, DESCENDING

from backend.app.core.config import BASE_DIR, get_settings
from backend.app.core.logging_config import logger

settings = get_settings()


class MongoMetadataStore:
    """Manages AI detection metadata and chatbot sessions in MongoDB with local JSON fallback."""

    def __init__(self) -> None:
        self._client: Optional[MongoClient] = None
        self._db = None
        self._connected = False
        self._error: Optional[str] = None
        self._fallback_dir = BASE_DIR / "database" / "mongo_fallback"
        self._connect()

    def _connect(self) -> None:
        try:
            self._client = MongoClient(settings.MONGODB_URI, serverSelectionTimeoutMS=2500)
            self._client.admin.command("ping")
            self._db = self._client[settings.MONGODB_DB]
            self._connected = True
            self._error = None
            self._ensure_indexes()
            logger.info("Connected to MongoDB at %s (db=%s)", settings.MONGODB_URI, settings.MONGODB_DB)
        except Exception as exc:
            self._connected = False
            self._error = str(exc)
            self._fallback_dir.mkdir(parents=True, exist_ok=True)
            logger.warning("MongoDB unavailable (%s); using local JSON fallback store.", exc)

    def _ensure_indexes(self) -> None:
        if not self._connected or self._db is None:
            return
        self._db["ai_detections"].create_index([("created_at", DESCENDING)])
        self._db["ai_detections"].create_index("report_id")
        self._db["chatbot_sessions"].create_index([("updated_at", DESCENDING)])
        self._db["chatbot_sessions"].create_index("session_id")

    def status(self) -> Dict[str, Any]:
        if self._connected and self._client is not None:
            try:
                self._client.admin.command("ping")
                return {"connected": True, "backend": "mongodb", "database": settings.MONGODB_DB}
            except Exception as exc:
                self._connected = False
                self._error = str(exc)
        return {
            "connected": False,
            "backend": "json_fallback",
            "error": self._error,
        }

    def _fallback_file(self, collection: str) -> Path:
        self._fallback_dir.mkdir(parents=True, exist_ok=True)
        return self._fallback_dir / f"{collection}.json"

    def _read_fallback(self, collection: str) -> List[Dict[str, Any]]:
        fp = self._fallback_file(collection)
        if not fp.exists():
            return []
        try:
            return json.loads(fp.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _write_fallback(self, collection: str, items: List[Dict[str, Any]]) -> None:
        fp = self._fallback_file(collection)
        fp.write_text(json.dumps(items, indent=2, default=str), encoding="utf-8")

    def save_detection(self, doc: Dict[str, Any]) -> str:
        doc = dict(doc)
        doc.setdefault("detection_id", uuid.uuid4().hex)
        doc.setdefault("created_at", datetime.now(timezone.utc).isoformat())

        if self._connected and self._db is not None:
            res = self._db["ai_detections"].insert_one(dict(doc))
            return doc["detection_id"] or str(res.inserted_id)

        items = self._read_fallback("ai_detections")
        items.append(doc)
        self._write_fallback("ai_detections", items)
        return doc["detection_id"]

    def get_detection(self, detection_id: str) -> Optional[Dict[str, Any]]:
        if self._connected and self._db is not None:
            doc = self._db["ai_detections"].find_one({"detection_id": detection_id}, {"_id": 0})
            return doc

        for item in self._read_fallback("ai_detections"):
            if item.get("detection_id") == detection_id:
                return item
        return None

    def link_detection_to_report(self, detection_id: str, report_id: int) -> None:
        if self._connected and self._db is not None:
            self._db["ai_detections"].update_one(
                {"detection_id": detection_id},
                {"$set": {"report_id": report_id}},
            )
            return

        items = self._read_fallback("ai_detections")
        for item in items:
            if item.get("detection_id") == detection_id:
                item["report_id"] = report_id
        self._write_fallback("ai_detections", items)

    def list_detections(self, limit: int = 50) -> List[Dict[str, Any]]:
        if self._connected and self._db is not None:
            return list(
                self._db["ai_detections"]
                .find({}, {"_id": 0})
                .sort("created_at", DESCENDING)
                .limit(limit)
            )
        items = self._read_fallback("ai_detections")
        return list(reversed(items[-limit:]))

    def append_chat_message(
        self,
        session_id: str,
        user_id: Optional[int],
        role: str,
        message: str,
        sources: Optional[List[Dict[str, Any]]] = None,
        provider: str = "local_rag",
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        entry = {
            "role": role,
            "message": message,
            "sources": sources or [],
            "provider": provider,
            "timestamp": now,
        }

        if self._connected and self._db is not None:
            self._db["chatbot_sessions"].update_one(
                {"session_id": session_id},
                {
                    "$setOnInsert": {"session_id": session_id, "user_id": user_id, "created_at": now},
                    "$set": {"updated_at": now},
                    "$push": {"messages": entry},
                },
                upsert=True,
            )
            return

        sessions = self._read_fallback("chatbot_sessions")
        target = next((s for s in sessions if s.get("session_id") == session_id), None)
        if target is None:
            target = {
                "session_id": session_id,
                "user_id": user_id,
                "created_at": now,
                "updated_at": now,
                "messages": [],
            }
            sessions.append(target)
        target["updated_at"] = now
        target["messages"].append(entry)
        self._write_fallback("chatbot_sessions", sessions)

    def get_chat_session(self, session_id: str) -> Dict[str, Any]:
        if self._connected and self._db is not None:
            doc = self._db["chatbot_sessions"].find_one({"session_id": session_id}, {"_id": 0})
            return doc or {"session_id": session_id, "messages": []}

        sessions = self._read_fallback("chatbot_sessions")
        target = next((s for s in sessions if s.get("session_id") == session_id), None)
        return target or {"session_id": session_id, "messages": []}


mongo_store = MongoMetadataStore()

