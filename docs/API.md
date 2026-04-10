# API Reference

The SurgiSim-3D API follows RESTful principles and uses JWT authentication for protected endpoints. All requests and responses are in JSON format.

**Base URL**: `http://localhost:8000/v1`

---

## 🔐 Authentication

### POST `/token`
Generate a JWT access token using OAuth2 password flow.

**Request Body (Form Data)**:
- `username`: (string)
- `password`: (string)

**Response**:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

> [!NOTE]
> Include the token in subsequent requests using the `Authorization: Bearer <token>` header.

---

## 🏥 Patient Management

### GET `/patient/demo`
Retrieves and initializes the default demo patient (Liver case).

**Response**:
```json
{
  "patient_id": "DEMO-001",
  "age": 54,
  "organ": "liver",
  "anatomy_model": { ... },
  "session_token": "DEMO"
}
```

### POST `/patient/load`
Loads a custom patient profile into the system.

**Request Body**:
```json
{
  "patient_id": "PT-7701",
  "age": 62,
  "organ": "brain",
  "comorbidities": ["hypertension"],
  "scan_metadata": { "resolution": "0.8mm" }
}
```

---

## 🔪 Simulation

### POST `/simulate`
Executes the full 7-agent pipeline for a specific surgical action.

**Requires Authentication**: Yes

**Request Body**:
```json
{
  "x": 1.25,
  "y": -0.42,
  "z": 0.15,
  "action_type": "incision",
  "patient_id": "DEMO"
}
```

**Response**:
```json
{
  "session_id": "DEMO",
  "risk_score": 0.87,
  "risk_level": "critical",
  "compliance_status": "BLOCKED",
  "can_proceed": false,
  "explanation": {
    "reasoning": "Incision intercepts the Right Hepatic Artery...",
    "alternatives": [{ "x": 1.1, "y": -0.5, "z": 0.1 }]
  },
  "audit_entry": { ... }
}
```

---

## 📊 Monitoring & Reports

### GET `/health`
System health check. Returns status and current request tracing ID.

### GET `/audit-log`
Returns a paginated list of all decisions made in the current session.

**Query Parameters**:
- `patient_id`: (string) Default: `DEMO`
- `page`: (int) Default: `1`
- `per_page`: (int) Default: `50`

### GET `/report`
Generates a comprehensive post-simulation summary.

**Requires Authentication**: Yes

**Response**:
```json
{
  "total_actions": 12,
  "high_risk_actions": 3,
  "compliance_violations": 1,
  "summary": "Procedure completed with safety warnings...",
  "improvement_suggestions": [
    "Review arterial corridors in segment VII."
  ]
}
```

### POST `/reset`
Clears the current session state and re-initializes the demo environment.

---

## 🚦 Error Codes

| Code | Description |
| :--- | :--- |
| `400` | Bad Request (Invalid parameters or missing patient load) |
| `401` | Unauthorized (Missing or invalid JWT token) |
| `429` | Too Many Requests (Rate limit exceeded: 60/min) |
| `500` | Internal Server Error (Agent pipeline failure) |
