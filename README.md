# Local LLM Chatbot (simpleWebGPT)

A lightweight FastAPI-based web chatbot that interfaces with local LLM models running through Ollama. Features real-time streaming responses and markdown formatting.

## 🎯 Project Goal

Provide a simple, accessible web interface for interacting with locally-hosted LLM models, with real-time streaming responses and proper markdown formatting.

## 🏗️ Project Structure

```
simpleWebGPT/
├── app.py                    # Main FastAPI application with routes and UI
├── README.md                 # This documentation file
├── venv/                     # Python virtual environment (auto-generated)
├── logs/                     # Server logs
│   ├── server.log           # Current session log
│   ├── server_YYYYMMDD.log  # Daily logs (auto-rotated)
│   └── rotate_logs.sh       # Log rotation script
└── testingtools/            # Testing utilities
    └── debug_chatbot.html   # Standalone debug page
```

## 🚀 Quick Start

```bash
cd simpleWebGPT
source venv/bin/activate
python app.py
```

Server runs on `http://localhost:8080`

## 🔧 Configuration

### Model Settings
Edit `AVAILABLE_MODELS` list in `app.py`:
```python
AVAILABLE_MODELS = ["qwen3.5:35b", "glm-4.7-flash", "qwen3-vl:32b", "nomic-embed-text"]
```

### Port Configuration
Edit port in `app.py`:
```python
uvicorn.run(app, host="0.0.0.0", port=8080)  # Change port here
```

## 📊 Logging

### Log Locations
- **Current session**: `logs/server.log`
- **Daily logs**: `logs/server_YYYYMMDD.log`
- **All logs**: `/Users/niuma001/.openclaw/workspace/simpleWebGPT/logs/`

### View Logs
```bash
# View current session logs
tail -f /Users/niuma001/.openclaw/workspace/simpleWebGPT/logs/server.log

# View today's daily log
tail -f /Users/niuma001/.openclaw/workspace/simpleWebGPT/logs/server_$(date +%Y%m%d).log

# View specific day's log
tail -f /Users/niuma001/.openclaw/workspace/simpleWebGPT/logs/server_20260303.log
```

### Log Rotation
The `rotate_logs.sh` script archives logs:
```bash
# Create dated backup
sh /Users/niuma001/.openclaw/workspace/simpleWebGPT/logs/rotate_logs.sh

# Automatically run before restart (or set as cron job)
```

### Log Files
- **server.log**: Current session only, overwritten each run
- **server_YYYYMMDD.log**: Appended throughout the day
- **rotate_logs.sh**: Compresses logs older than 1 day

## 🧪 Testing Tools

### Debug Chatbot Page
Located at: `/Users/niuma001/.openclaw/workspace/simpleWebGPT/testingtools/debug_chatbot.html`

**Features:**
- Test non-streaming API (`/generate` endpoint)
- Test streaming API (`/generate-stream` endpoint)
- Real-time console logging of all API requests
- Shows response headers, status codes, and data
- Color-coded success/error/warning messages

**How to use:**
1. Open Safari Private Mode (Cmd+Shift+N)
2. File → Open File (Cmd+O)
3. Navigate to `testingtools/debug_chatbot.html`
4. Click "Test Non-Streaming API" or "Test Streaming API"
5. Review results in API Test Results and Console Debug Log sections

**What it shows:**
- Request IDs and timestamps
- Response status codes (200 = OK, 405 = Method Not Allowed, etc.)
- All response headers
- Raw JSON responses
- Streaming chunk details
- Parsing errors and failures

## 🔍 Troubleshooting

### Chat Not Appearing in Browser
1. **Clear Safari cache:**
   - Develop → Empty Caches (Cmd+Opt+R)
   - Close all localhost tabs
   - Open new Private Window (Cmd+Shift+N)
   - Go to http://localhost:8080

2. **Check console logs:**
   - Press F12 to open Developer Tools
   - Look for: "Chatbot page loaded successfully!"
   - Look for: "Form submit event triggered!"

3. **Use debug tool:**
   - Open testingtools/debug_chatbot.html
   - Run test to see exact server response

### Server Not Starting
1. Check if port is in use:
```bash
lsof -i :8080
```

2. Kill existing processes:
```bash
kill -9 $(ps aux | grep "python app.py" | grep -v grep | awk '{print $2}')
```

3. Restart server:
```bash
cd simpleWebGPT
source venv/bin/activate
python app.py
```

### Streaming Issues
1. Check logs for errors:
```bash
tail -f logs/server.log
```

2. Verify Ollama is running:
```bash
ollama list
```

3. Test API directly:
```bash
curl -sX POST http://localhost:8080/generate -H "Content-Type: application/json" \
  -d '{"prompt":"test","model":"glm-4.7-flash"}'
```

### CORS Issues (if accessing from different origin)
CORS middleware is enabled by default. Check `app.py`:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Change to specific origins for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

## 📝 Server Logs

### Log Levels
- **INFO**: General operation messages
- **WARNING**: Non-critical issues (empty prompts, etc.)
- **ERROR**: Errors in generation/streaming

### Sample Log Entries
```
INFO: Processing generate request for model: glm-4.7-flash
INFO: Generate successful: 234 chars returned
INFO: Processing stream request for model: qwen3.5:35b
WARNING: Empty prompt received
ERROR: Stream error: Connection reset by peer
```

### Monitoring Logs
```bash
# Real-time monitoring
tail -f logs/server.log

# Search for errors
grep ERROR logs/server.log

# Count requests
grep -c "Processing.*request" logs/server.log
```

## 🔐 Security Considerations

### Current Security
- **CORS**: Allows all origins (use specific origins in production)
- **Authentication**: None (suitable for local/private use)
- **Rate limiting**: Not implemented

### For Production Use
```python
# Add authentication
from fastapi.security import HTTPBearer, HTTPBasicCredentials

# Add rate limiting
from slowapi import Limiter
from slowapi.util import get_remote_address

# Configure CORS for specific origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
```

## 🐛 Known Issues

1. **Regex Escaping**: JavaScript regex patterns must use double backslashes in Python string templates
2. **Safari Caching**: Requires hard refresh (Cmd+Shift+R) to load new JavaScript
3. **Streaming Batching**: Browser/network may combine chunks - normal behavior
4. **Network Requests**: CORS preflight (OPTIONS) requests show 405 - not critical for functionality

## 🔧 Maintenance Tasks

### Regular Maintenance
```bash
# Daily log rotation
cd logs && sh rotate_logs.sh

# Weekly cleanup of old compressed logs
find logs -name "*.log.gz" -mtime +7 -delete
```

### Performance Tips
- Keep Ollama model loaded for faster responses
- Use smaller models (glm-4.7-flash) for quicker streaming
- Monitor log file sizes
- Restart server periodically to clear memory

## 📋 Quick Reference

| Command | Purpose |
|---------|--------|
| `python app.py` | Start server |
| `pkill -f "python app.py"` | Stop server |
| `tail -f logs/server.log` | View logs |
| `open logs/server.log` | Open logs in editor |
| `lsof -i :8080` | Check port usage |
| `ollama list` | Check available models |
| `sh logs/rotate_logs.sh` | Rotate logs |
| `open testingtools/debug_chatbot.html` | Open debug page |

## 📈 Current Status

- **Server**: Running on port 8080
- **CORS**: Enabled (all origins)
- **Logging**: Active with rotation
- **Testing Tools**: Available in testingtools/
- **API Endpoints**: `/`, `/generate`, `/generate-stream`

## 🤝 Contributing

To improve this project:
1. Check console logs for JavaScript errors
2. Review server logs for API issues
3. Use debug_chatbot.html for troubleshooting
4. Test changes in Safari Private Mode

## 📄 License

MIT License - Feel free to use and modify for your needs.

---

**Project Health Checklist:**
- ✅ Server running on port 8080
- ✅ Logs directory exists with active logging
- ✅ Testing tools available and functional
- ✅ CORS middleware configured
- ✅ Ollama connection verified
- ✅ Streaming API operational
- ✅ Browser console logs working

**Last Updated**: 2026-03-03
