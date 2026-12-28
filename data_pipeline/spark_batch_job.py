"""PySpark Batch Processing Demonstration for SARTHI AI Road Damage Reports."""

from datetime import datetime, timezone
from typing import Any, Dict, List
import json

from sqlalchemy.orm import Session

from backend.app.core.config import BASE_DIR
from backend.app.core.logging_config import logger
from backend.app.models.sql_models import Report


def run_spark_batch_analysis(db: Session) -> Dict[str, Any]:
    """Run an Apache Spark local batch aggregation job over road damage report data."""
    reports = db.query(Report).all()
    records: List[Dict[str, Any]] = [
        {
            "id": r.id,
            "report_code": r.report_code,
            "damage_category": r.damage_category,
            "severity": r.severity,
            "status": r.status,
            "ward": r.ward or "Unspecified",
            "latitude": float(r.latitude),
            "longitude": float(r.longitude),
        }
        for r in reports
    ]

    if not records:
        return {
            "engine": "Apache PySpark",
            "status": "completed_empty",
            "total_processed": 0,
            "by_category": [],
            "by_ward_severity": [],
        }

    from pyspark.sql import SparkSession  # type: ignore
    from pyspark.sql import functions as F  # type: ignore

    spark = None
    try:
        spark = (
            SparkSession.builder.appName("SARTHI-AI-Batch-Analytics")
            .master("local[1]")
            .config("spark.ui.enabled", "false")
            .config("spark.sql.shuffle.partitions", "2")
            .getOrCreate()
        )
        spark.sparkContext.setLogLevel("ERROR")

        sdf = spark.createDataFrame(records)
        total = sdf.count()

        cat_agg = (
            sdf.groupBy("damage_category")
            .agg(
                F.count("*").alias("report_count"),
                F.sum(F.when(F.col("severity").isin("High", "Critical"), 1).otherwise(0)).alias("urgent_count"),
            )
            .orderBy(F.desc("report_count"))
            .collect()
        )

        ward_agg = (
            sdf.groupBy("ward", "status")
            .agg(F.count("*").alias("count"))
            .orderBy(F.desc("count"))
            .limit(15)
            .collect()
        )

        result = {
            "engine": f"Apache PySpark {spark.version}",
            "status": "completed",
            "executed_at": datetime.now(timezone.utc).isoformat(),
            "total_processed": int(total),
            "by_category": [row.asDict() for row in cat_agg],
            "by_ward_status": [row.asDict() for row in ward_agg],
        }

        out_path = BASE_DIR / "reports" / "generated" / "spark_batch_output.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        result["output_file"] = out_path.relative_to(BASE_DIR).as_posix()
        return result
    except Exception as exc:
        logger.warning("PySpark execution encountered an issue: %s", exc)
        return {
            "engine": "Apache PySpark",
            "status": "error",
            "error": str(exc),
            "total_processed": len(records),
        }
    finally:
        if spark is not None:
            try:
                spark.stop()
            except Exception:
                pass

