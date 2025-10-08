# SSE Test Development with Claude Code

## Project Overview
This project focuses on Server-Sent Events (SSE) test development using Claude Code CLI for vibe coding.

## Development Environment
- Claude Code CLI
- Working Directory: C:\workspace\ities\repository

## SSE Testing Goals
- [x] Set up SSE server implementation
- [x] Create SSE client test cases
- [x] Implement connection handling tests
- [x] Test event streaming and parsing
- [x] Verify reconnection logic
- [x] Handle error scenarios

## Vibe Coding Guidelines
When working with Claude Code CLI:
1. Use natural language to describe features and tests
2. Iterate quickly with immediate feedback
3. Leverage Claude's understanding of SSE protocols
4. Focus on test-driven development

## SSE Implementation Checklist
### Server Side
- [x] Event stream endpoint setup
- [x] Content-Type: text/event-stream header
- [x] Event formatting (id, event, data fields)
- [x] Keep-alive mechanism
- [x] Connection management

### Client Side
- [x] EventSource API usage
- [x] Event listeners (open, message, error)
- [x] Custom event types
- [x] Reconnection handling
- [x] Error handling and recovery

### Testing Strategy
- [x] Unit tests for event parsing
- [x] Integration tests for connection flow
- [x] Load testing for multiple connections
- [x] Error scenario testing
- [x] Reconnection behavior validation

## Notes
- SSE provides one-way communication from server to client
- Useful for real-time updates, notifications, and live feeds
- Built on standard HTTP, no special protocol required
- Automatic reconnection is handled by EventSource API

## Implementation Complete! ✓

Technology Stack: **Python + FastAPI + pytest**

### What's Been Created:
1. **SSE Server** (`server/main.py`)
   - `/events` - Basic event stream with timestamps
   - `/events/custom` - Custom event types (heartbeat, update, notification)
   - `/events/triggered` - Event-driven updates via POST
   - `/trigger` - Trigger events to connected clients

2. **Server Tests** (`tests/test_server.py`)
   - Endpoint header validation
   - Event format verification
   - Connection handling
   - Concurrent connections

3. **Client Integration Tests** (`tests/test_client.py`)
   - Event parsing and structure validation
   - Counter increment verification
   - Custom event type handling
   - Triggered events
   - Error handling and reconnection

4. **Example Client** (`client_example.py`)
   - Interactive SSE client
   - Pretty-print events
   - Trigger events manually

5. **Web Frontend** (`static/index.html`)
   - Beautiful, interactive web interface
   - 3 tabs for different SSE endpoints (Basic, Custom, Triggered)
   - Real-time event logging with syntax highlighting
   - Statistics dashboard for each event type
   - Connection management (connect/disconnect)
   - Event triggering with custom JSON payload
   - Responsive design with modern UI/UX

### Quick Start:
```bash
# Install dependencies
pip install -r requirements.txt

# Run server
uvicorn server.main:app --reload

# Access web frontend
# Open browser: http://localhost:8000

# Run tests
pytest tests/ -v

# Try command-line client
python client_example.py
python client_example.py custom
python client_example.py trigger
```

## Next Steps
1. Run the tests and verify everything works
2. Open the web frontend in your browser (http://localhost:8000)
3. Experiment with different SSE endpoints using the interactive UI
4. Try the command-line client for scripting scenarios
5. Customize event types for your use case
6. Add more advanced scenarios (authentication, filtering, etc.)
