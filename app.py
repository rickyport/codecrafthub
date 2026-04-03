from flask import Flask, jsonify, request, abort
import json
import os
from datetime import datetime

app = Flask(__name__)

# File where courses will be stored
DATA_FILE = 'courses.json'

# Allowed status values for a course
ALLOWED_STATUSES = {"Not Started", "In Progress", "Completed"}


def load_courses():
    """
    Load courses from the JSON file.
    If file doesn't exist, create it with an empty list.
    """
    if not os.path.exists(DATA_FILE):
        # Create the file with an empty list
        try:
            with open(DATA_FILE, 'w') as f:
                json.dump([], f)
        except IOError:
            abort(500, description="Failed to create data file.")
        return []

    try:
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    except (IOError, json.JSONDecodeError):
        abort(500, description="Failed to read data file or file is corrupted.")


def save_courses(courses):
    """
    Save the list of courses to the JSON file.
    """
    try:
        with open(DATA_FILE, 'w') as f:
            json.dump(courses, f, indent=2)
    except IOError:
        abort(500, description="Failed to write data file.")


def get_next_id(courses):
    """
    Generate the next course ID (auto-increment).
    """
    if not courses:
        return 1
    return max(course['id'] for course in courses) + 1


def validate_date(date_text):
    """
    Validate the target_date format (YYYY-MM-DD).
    """
    try:
        datetime.strptime(date_text, '%Y-%m-%d')
        return True
    except ValueError:
        return False


def validate_course_data(data, require_all_fields=True):
    """
    Validate incoming course data.
    If require_all_fields=True, all fields must be present.
    Otherwise, partial updates are allowed.
    """
    required_fields = ['name', 'description', 'target_date', 'status']

    # Check required fields presence
    if require_all_fields:
        missing = [field for field in required_fields if field not in data]
        if missing:
            abort(400, description=f"Missing required fields: {', '.join(missing)}")

    # Validate status if present
    if 'status' in data and data['status'] not in ALLOWED_STATUSES:
        abort(400, description=f"Invalid status value. Allowed: {', '.join(ALLOWED_STATUSES)}")

    # Validate target_date if present
    if 'target_date' in data and not validate_date(data['target_date']):
        abort(400, description="Invalid target_date format. Use YYYY-MM-DD.")


@app.route('/api/courses', methods=['POST'])
def create_course():
    """
    Create a new course.
    Expects JSON with name, description, target_date, and status.
    """
    if not request.is_json:
        abort(400, description="Request body must be JSON.")

    data = request.get_json()
    validate_course_data(data, require_all_fields=True)

    courses = load_courses()

    new_course = {
        'id': get_next_id(courses),
        'name': data['name'],
        'description': data['description'],
        'target_date': data['target_date'],
        'status': data['status'],
        'created_at': datetime.utcnow().isoformat() + 'Z'  # ISO 8601 format in UTC
    }

    courses.append(new_course)
    save_courses(courses)

    return jsonify(new_course), 201  # 201 Created


@app.route('/api/courses', methods=['GET'])
def get_courses():
    """
    Get a list of all courses.
    """
    courses = load_courses()
    return jsonify(courses)


@app.route('/api/courses/<int:course_id>', methods=['GET'])
def get_course(course_id):
    """
    Get details of a specific course by ID.
    """
    courses = load_courses()
    course = next((c for c in courses if c['id'] == course_id), None)
    if course is None:
        abort(404, description="Course not found.")
    return jsonify(course)


@app.route('/api/courses/<int:course_id>', methods=['PUT'])
def update_course(course_id):
    """
    Update an existing course by ID.
    Accepts partial or full course data in JSON.
    """
    if not request.is_json:
        abort(400, description="Request body must be JSON.")

    data = request.get_json