"""Flask REST API for the Dockerized Student Management System."""

import logging
import os
import re
from flask import Flask, jsonify, request
from mysql.connector import Error, errorcode

from database import check_db_health, ensure_schema, get_connection, wait_for_db

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
STUDENT_ID_REGEX = re.compile(r"^[A-Za-z0-9_-]{2,20}$")
PHONE_REGEX = re.compile(r"^[0-9+\-\s()]{7,20}$")


def validate_student_payload(payload):
    """Validate and normalize student fields from JSON request data."""
    if not isinstance(payload, dict):
        return None, "Request body must be a JSON object."

    student_id = str(payload.get("student_id", "")).strip()
    full_name = str(payload.get("full_name", "")).strip()
    email = str(payload.get("email", "")).strip().lower()
    department = str(payload.get("department", "")).strip()
    phone_number = str(payload.get("phone_number", "")).strip()
    raw_year = payload.get("year")

    if not STUDENT_ID_REGEX.match(student_id):
        return None, "Student ID must be 2-20 characters (letters, numbers, '-' or '_')."

    if not (2 <= len(full_name) <= 100):
        return None, "Full Name must be between 2 and 100 characters."

    if len(email) > 120 or not EMAIL_REGEX.match(email):
        return None, "Please enter a valid email address."

    if not (2 <= len(department) <= 80):
        return None, "Department must be between 2 and 80 characters."

    try:
        year = int(raw_year)
    except (TypeError, ValueError):
        return None, "Year must be a number between 1 and 6."

    if not (1 <= year <= 6):
        return None, "Year must be between 1 and 6."

    digits_only = re.sub(r"\D", "", phone_number)
    if not PHONE_REGEX.match(phone_number) or len(digits_only) < 7:
        return None, "Phone Number must contain 7-20 valid phone characters."

    return {
        "student_id": student_id,
        "full_name": full_name,
        "email": email,
        "department": department,
        "year": year,
        "phone_number": phone_number,
    }, None


def serialize_student(row):
    """Convert a database dictionary row into a JSON-safe response dictionary."""
    return {
        "id": row["id"],
        "student_id": row["student_id"],
        "full_name": row["full_name"],
        "email": row["email"],
        "department": row["department"],
        "year": row["year"],
        "phone_number": row["phone_number"],
        "created_at": row["created_at"].isoformat() if row.get("created_at") else None,
        "updated_at": row["updated_at"].isoformat() if row.get("updated_at") else None,
    }


def create_app(init_db=True):
    """Application factory so tests can instantiate Flask without live MySQL."""
    flask_app = Flask(__name__)

    if init_db:
        wait_for_db()
        ensure_schema()

    @flask_app.get("/api/health")
    def health():
        try:
            check_db_health()
            return jsonify({"status": "healthy", "database": "connected"}), 200
        except Error as exc:
            logger.error("Health check failed: %s", exc)
            return jsonify({"status": "unhealthy", "database": "disconnected"}), 503

    @flask_app.get("/api/students")
    def list_students():
        search = request.args.get("q", "").strip()
        conn = get_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            if search:
                like_term = f"%{search}%"
                cursor.execute(
                    """
                    SELECT id, student_id, full_name, email, department, year, phone_number,
                           created_at, updated_at
                    FROM students
                    WHERE student_id LIKE %s
                       OR full_name LIKE %s
                       OR email LIKE %s
                       OR department LIKE %s
                       OR phone_number LIKE %s
                       OR CAST(year AS CHAR) LIKE %s
                    ORDER BY id DESC
                    """,
                    (like_term, like_term, like_term, like_term, like_term, like_term),
                )
            else:
                cursor.execute(
                    """
                    SELECT id, student_id, full_name, email, department, year, phone_number,
                           created_at, updated_at
                    FROM students
                    ORDER BY id DESC
                    """
                )
            rows = cursor.fetchall()
            cursor.close()
            return jsonify({"students": [serialize_student(r) for r in rows]}), 200
        except Error as exc:
            logger.exception("Database error listing students: %s", exc)
            return jsonify({"error": "Failed to fetch students."}), 500
        finally:
            conn.close()

    @flask_app.post("/api/students")
    def create_student():
        data, err = validate_student_payload(request.get_json(silent=True))
        if err:
            return jsonify({"error": err}), 400

        conn = get_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                INSERT INTO students (student_id, full_name, email, department, year, phone_number)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    data["student_id"],
                    data["full_name"],
                    data["email"],
                    data["department"],
                    data["year"],
                    data["phone_number"],
                ),
            )
            new_id = cursor.lastrowid
            conn.commit()
            cursor.execute(
                """
                SELECT id, student_id, full_name, email, department, year, phone_number,
                       created_at, updated_at
                FROM students
                WHERE id = %s
                """,
                (new_id,),
            )
            created = cursor.fetchone()
            cursor.close()
            return jsonify({"message": "Student registered successfully.", "student": serialize_student(created)}), 201
        except Error as exc:
            conn.rollback()
            if exc.errno == errorcode.ER_DUP_ENTRY:
                return jsonify({"error": "A student with this Student ID or Email already exists."}), 409
            logger.exception("Database error creating student: %s", exc)
            return jsonify({"error": "Failed to register student."}), 500
        finally:
            conn.close()

    @flask_app.put("/api/students/<int:record_id>")
    def update_student(record_id):
        data, err = validate_student_payload(request.get_json(silent=True))
        if err:
            return jsonify({"error": err}), 400

        conn = get_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute("SELECT id FROM students WHERE id = %s", (record_id,))
            if not cursor.fetchone():
                cursor.close()
                return jsonify({"error": "Student record not found."}), 404

            cursor.execute(
                """
                UPDATE students
                SET student_id = %s,
                    full_name = %s,
                    email = %s,
                    department = %s,
                    year = %s,
                    phone_number = %s
                WHERE id = %s
                """,
                (
                    data["student_id"],
                    data["full_name"],
                    data["email"],
                    data["department"],
                    data["year"],
                    data["phone_number"],
                    record_id,
                ),
            )
            conn.commit()
            cursor.execute(
                """
                SELECT id, student_id, full_name, email, department, year, phone_number,
                       created_at, updated_at
                FROM students
                WHERE id = %s
                """,
                (record_id,),
            )
            updated = cursor.fetchone()
            cursor.close()
            return jsonify({"message": "Student updated successfully.", "student": serialize_student(updated)}), 200
        except Error as exc:
            conn.rollback()
            if exc.errno == errorcode.ER_DUP_ENTRY:
                return jsonify({"error": "Another student already uses this Student ID or Email."}), 409
            logger.exception("Database error updating student: %s", exc)
            return jsonify({"error": "Failed to update student."}), 500
        finally:
            conn.close()

    @flask_app.delete("/api/students/<int:record_id>")
    def delete_student(record_id):
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM students WHERE id = %s", (record_id,))
            deleted_count = cursor.rowcount
            conn.commit()
            cursor.close()
            if deleted_count == 0:
                return jsonify({"error": "Student record not found."}), 404
            return jsonify({"message": "Student deleted successfully."}), 200
        except Error as exc:
            conn.rollback()
            logger.exception("Database error deleting student: %s", exc)
            return jsonify({"error": "Failed to delete student."}), 500
        finally:
            conn.close()

    return flask_app


if __name__ == "__main__":
    app = create_app(init_db=True)
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
else:
    # Loaded by Gunicorn in production container
    if os.environ.get("SKIP_DB_INIT", "0") != "1":
        app = create_app(init_db=True)
