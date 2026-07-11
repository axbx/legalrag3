# API Error and Request Context Contract

Every API response includes an `X-Request-ID` header. A valid incoming
`X-Request-ID` is propagated; otherwise the API generates a UUID. The same ID
appears in error bodies so a caller can correlate a failure with audit-safe
request logs.

All HTTP, validation, and unexpected errors use this envelope:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed",
    "details": [
      {
        "location": ["body", "field"],
        "message": "Input should be a valid integer",
        "type": "int_parsing"
      }
    ]
  },
  "request_id": "0f16fd7b-43b1-4e51-a433-b81ca17a11fe"
}
```

`details` is present only when safe field-level validation information is
available. It excludes submitted values. Unexpected errors return a generic
message and never expose exception text.

The `uvicorn.error.legalrag.requests` logger emits one
`http_request_completed` record per request with `request_id`, HTTP method,
route template, status code, and elapsed milliseconds. Request bodies, query
strings, prompts, document text, source excerpts, credentials, and exception
messages are not logged by this hook.
