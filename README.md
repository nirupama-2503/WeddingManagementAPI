# Wedding Management API

A RESTful backend application built using **Python, FastAPI, and SQLAlchemy** to manage wedding-related information, including guests, events, vendors, and expenses.

The project demonstrates backend development concepts such as CRUD operations, relational database management, authentication, authorization, pagination, filtering, file management, and API performance monitoring.

## Features

### Core API Features
- Guest management
- Event management
- Vendor management
- Vendor-to-event assignments
- Expense management
- CRUD operations
- SQLAlchemy ORM and relational database relationships
- Pydantic request and response validation

### Authentication and Authorization
- JWT-based authentication
- Password hashing using Argon2
- Role-based access control (RBAC)
- Protected API endpoints
- Admin user management
- User role and account status management
- Inactive account protection

### API Improvements
- Pagination
- Filtering and sorting
- Centralized application configuration
- Environment variable management
- CORS middleware
- API rate limiting using SlowAPI

### Logging and Exception Handling
- Centralized application logging
- HTTP request logging (method, endpoint, status code, and processing time)
- Application startup and shutdown logging
- Router-level logging
- Exception logging with traceback information
- Centralized exception handlers
- Consistent validation and error responses
- File-based logging (`logs/app.log`)

### Performance Monitoring
- Request processing time measurement
- Custom `X-Process-Time` response header
- Request performance logging using Python's `time.perf_counter()`

### File Management
- Secure file upload functionality
- Supported formats: PDF, DOCX, JPG, JPEG, and PNG
- Maximum upload size of 10 MB
- File extension, MIME type, and file signature validation
- DOCX document structure validation
- Unique server-generated filenames
- Database storage of file metadata
- Event-based file organization
- Authenticated file listing and downloads
- File deletion restricted to the uploader or an administrator

### API Documentation
- Automatic interactive API documentation using Swagger UI
- ReDoc documentation

## Technologies

- Python 3.12
- FastAPI
- SQLAlchemy
- Pydantic
- Pydantic Settings
- SQLite
- PyJWT
- pwdlib (Argon2)
- SlowAPI
- Python Multipart
- Uvicorn

## Authentication and Authorization

The application uses JWT (JSON Web Token) authentication.

- Users can register and log in.
- Passwords are hashed before being stored.
- Successful login generates an access token.
- Protected endpoints require a valid Bearer token.
- Role-based authorization distinguishes between regular users and administrators.
- Administrators can manage users and update their roles and account status.
- Inactive accounts cannot access protected resources.

### User Roles

| Role | Permissions |
|---|---|
| User | Access authenticated application operations |
| Admin | User management and administrative operations, in addition to regular application operations |

## API Endpoints

### Authentication

| Method | Endpoint | Access |
|---|---|---|
| POST | `/auth/register` | Public |
| POST | `/auth/login` | Public |

Login requests are rate-limited to 5 requests per minute per IP address.

### Users

| Method | Endpoint | Access |
|---|---|---|
| GET | `/users/me` | Authenticated |
| GET | `/users/` | Admin |
| PATCH | `/users/{user_id}/role` | Admin |
| PATCH | `/users/{user_id}/status` | Admin |

### Events

| Method | Endpoint | Access |
|---|---|---|
| POST | `/events/` | Authenticated |
| GET | `/events/` | Public |
| GET | `/events/{event_id}` | Public |
| GET | `/events/{event_id}/expenses` | Public |
| GET | `/events/{event_id}/guests` | Public |
| PUT | `/events/{event_id}` | Authenticated |
| PATCH | `/events/{event_id}` | Authenticated |
| DELETE | `/events/{event_id}` | Authenticated |

### Guests

| Method | Endpoint | Access |
|---|---|---|
| GET | `/guests/` | Public |
| POST | `/guests/` | Authenticated |
| GET | `/guests/{guest_id}` | Public |
| GET | `/guests/{guest_id}/events` | Public |
| POST | `/guests/{guest_id}/events/{event_id}` | Authenticated |
| PUT | `/guests/{guest_id}` | Authenticated |
| DELETE | `/guests/{guest_id}` | Authenticated |

### Vendors

| Method | Endpoint | Access |
|---|---|---|
| POST | `/vendors/` | Authenticated |
| POST | `/vendors/assign-event` | Authenticated |
| GET | `/vendors/` | Public |
| GET | `/vendors/{vendor_id}` | Public |
| GET | `/vendors/events/{event_id}/vendors` | Public |
| PUT | `/vendors/assignments/{assignment_id}/cost` | Authenticated |
| PUT | `/vendors/{vendor_id}` | Authenticated |
| DELETE | `/vendors/{vendor_id}` | Authenticated |
| DELETE | `/vendors/assignments/{assignment_id}` | Authenticated |

### Expenses

| Method | Endpoint | Access |
|---|---|---|
| POST | `/expenses/` | Authenticated |
| GET | `/expenses/` | Public |
| GET | `/expenses/total` | Public |
| GET | `/expenses/{expense_id}` | Public |
| PUT | `/expenses/{expense_id}` | Authenticated |
| DELETE | `/expenses/{expense_id}` | Authenticated |

### File Uploads

| Method | Endpoint | Access |
|---|---|---|
| POST | `/files/events/{event_id}` | Authenticated |
| GET | `/files/events/{event_id}` | Authenticated |
| GET | `/files/{file_id}/download` | Authenticated |
| DELETE | `/files/{file_id}` | Uploader or Admin |

**Access levels:** Public endpoints do not require authentication. Authenticated endpoints require a valid JWT Bearer token. Admin endpoints additionally require the administrator role.

**File access note:** Authenticated users can currently list and download files when they know the relevant event or file ID. Event-specific access restrictions are not implemented.

## Pagination, Filtering, and Sorting

The API supports pagination to retrieve records in manageable batches instead of loading all records at once.

Filtering allows records to be retrieved based on specified conditions, while sorting controls the order in which records are returned.

These features help improve API usability and database query efficiency.

## Rate Limiting

SlowAPI is used to control the frequency of requests to the login endpoint.

- Login endpoint limit: 5 requests per minute.
- Client identification: IP address.
- Exceeding the configured limit returns HTTP 429 (Too Many Requests).

The current limiter uses its default in-memory storage.

## File Upload Implementation

Uploaded files are stored in the application's `uploads/` directory.

The database stores file metadata, including:

- Original filename
- Stored filename
- Content type
- File size
- Associated event
- Uploading user
- Upload timestamp

Files are assigned unique server-generated filenames to avoid filename collisions.

The `uploads/` directory is excluded from Git version control through `.gitignore`.

## Project Structure

```text
FastAPI practice/
│
├── routers/
│   ├── auth.py
│   ├── users.py
│   ├── guests.py
│   ├── events.py
│   ├── vendors.py
│   ├── expenses.py
│   └── files.py
│
├── uploads/
│
├── config.py
├── database.py
├── models.py
├── schemas.py
├── security.py
├── rate_limiter.py
├── file_storage.py
├── logging_config.py
├── exceptions.py
├── create_admin.py
├── main.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/nirupama-2503/WeddingManagementAPI.git
cd WeddingManagementAPI
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Generate a secure JWT secret:

```powershell
$jwtSecret = python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Open `.env` and replace the placeholder for `JWT_SECRET_KEY` with the generated value.

The environment configuration includes:

```text
JWT_SECRET_KEY=your_generated_secret
DATABASE_URL=sqlite:///./wedding.db
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

Do not commit `.env` or expose your JWT secret.

### 5. Create the initial administrator account

```bash
python create_admin.py
```

Follow the prompts to create the administrator account.

### 6. Run the application

```bash
uvicorn main:app --reload
```

The API will be available at:

```text
http://127.0.0.1:8000
```

## API Documentation

FastAPI provides interactive API documentation.

- **Swagger UI:** http://127.0.0.1:8000/docs
- **ReDoc:** http://127.0.0.1:8000/redoc

Use Swagger UI to explore the available endpoints and interact with the API.

## Database

The application uses SQLite with SQLAlchemy ORM for database operations.

The database URL is configurable through environment variables. The default development database is `wedding.db`.

## Configuration and Security

- Application settings are centralized using Pydantic Settings.
- Sensitive configuration values are supplied through environment variables.
- JWT secrets are not stored in source code.
- Passwords are stored as hashes rather than plaintext.
- File uploads undergo extension, MIME type, signature, and size validation.
- Uploaded files are assigned unique storage names.
- `.env`, database files, logs, and uploaded files are excluded from version control.

## Future Improvements

- Automated testing with Pytest
- Redis-based distributed rate limiting
- Background task processing
- Event-specific file access permissions
- Cloud-based file storage
- Docker support
- Application deployment
- Gradio frontend integration
- GenAI-powered wedding management features
