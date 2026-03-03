from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel
import requests
import markdown
import json
import asyncio
import os
import logging
from datetime import datetime

# Create logs directory if not exists
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

# Configure logging
LOG_FILE = os.path.join(LOG_DIR, f"server_{datetime.now().strftime('%Y%m%d')}.log")
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

app = FastAPI()

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

OLLAMA_API_URL = "http://127.0.0.1:11434/api/generate"
AVAILABLE_MODELS = ["qwen3.5:35b", "glm-4.7-flash", "qwen3-vl:32b", "nomic-embed-text"]

class GenerateRequest(BaseModel):
    prompt: str = ""
    model: str = "qwen3.5:35b"

@app.post("/generate")
def generate_response(request: GenerateRequest):
    logger.info(f"Processing generate request for model: {request.model}")
    model = request.model
    prompt = request.prompt
    
    if not prompt:
        logger.warning("Empty prompt received")
        raise HTTPException(status_code=400, detail="Prompt is required")
    
    try:
        response = requests.post(
            OLLAMA_API_URL,
            json={"model": model, "prompt": prompt, "stream": False},
            timeout=30
        )
        response.raise_for_status()
        data = response.json()
        raw_text = data["response"]
        html_content = markdown.markdown(raw_text, extensions=['fenced_code', 'tables'])
        logger.info(f"Generate successful: {len(html_content)} chars returned")
        return {"response": html_content, "model": model}
    except Exception as e:
        logger.error(f"Generate error: {str(e)}")
        return {"response": f"Error: {str(e)}", "model": model}

@app.post("/generate-stream")
def generate_stream(request: GenerateRequest):
    logger.info(f"Processing stream request for model: {request.model}")
    model = request.model
    prompt = request.prompt
    
    if not prompt:
        logger.warning("Empty prompt received")
        raise HTTPException(status_code=400, detail="Prompt is required")
    
    async def event_generator():
        try:
            stream_resp = requests.post(
                OLLAMA_API_URL,
                json={"model": model, "prompt": prompt, "stream": True},
                stream=True,
                timeout=60
            )
            stream_resp.raise_for_status()
            
            for chunk in stream_resp.iter_lines():
                if chunk:
                    try:
                        data = json.loads(chunk.decode('utf-8'))
                        if 'response' in data:
                            if data['response']:
                                yield f"data: {json.dumps({'text': data['response'], 'model': model})}\n\n"
                            await asyncio.sleep(0)
                    except json.JSONDecodeError:
                        continue
                    except Exception as e:
                        logger.error(f"Stream processing error: {str(e)}")
                        continue
            
            yield f"data: {json.dumps({'done': True, 'model': model})}\n\n"
            logger.info(f"Stream completed for model: {model}")
            
        except Exception as e:
            logger.error(f"Stream error: {str(e)}")
            yield f"data: {json.dumps({'error': str(e), 'model': model})}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"}
    )

# JavaScript for the chat interface
CHAT_SCRIPT = '''
const form = document.getElementById('chat-form');
const generateBtn = document.getElementById('generate-btn');
const responseDiv = document.getElementById('response');
const promptInput = document.getElementById('prompt');

if (!form || !generateBtn || !responseDiv) {
    console.error('Chatbot HTML elements not found!');
} else {
    console.log('Chatbot elements found, initializing...');
}

form.addEventListener('submit', async function(event) {
    console.log('Form submit event triggered!');
    event.preventDefault();
    
    const prompt = promptInput.value.trim();
    const model = document.getElementById('model-select').value;
    
    console.log('Form data - Prompt:', prompt);
    console.log('Form data - Model:', model);
    
    if (!prompt) {
        alert('Please enter a message!');
        console.warn('Empty prompt submitted');
        return;
    }

    generateBtn.disabled = true;
    generateBtn.textContent = 'Generating...';
    responseDiv.className = '';
    responseDiv.innerHTML = '<span class="loading">Starting generation with ' + model + '...</span>';
    console.log('Button disabled, loading message displayed');

    try {
        console.log('Sending request to /generate-stream...');
        const response = await fetch('/generate-stream', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({prompt: prompt, model: model})
        });

        console.log('Received response:', response.status, response.statusText);

        if (!response.ok) {
            throw new Error('Request failed: ' + response.status + ' ' + response.statusText);
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let accumulatedText = '';

        console.log('Starting to read stream...');

        while (true) {
            const {done, value} = await reader.read();
            if (done) {
                console.log('Stream read complete');
                break;
            }
            
            const chunk = decoder.decode(value, {stream: true});
            const lines = chunk.split('\\n');
            
            console.log('Processing', lines.length, 'lines from chunk');
            
            for (const line of lines) {
                if (line.startsWith('data: ')) {
                    try {
                        const data = JSON.parse(line.substring(6));
                        console.log('Parsed data:', data);
                        
                        if (data.error) {
                            responseDiv.className = 'error';
                            responseDiv.innerHTML = '<strong>⚠️ Error:</strong> ' + data.error;
                        } else if (data.text) {
                            accumulatedText += data.text;
                            responseDiv.innerHTML = formatMarkdown(accumulatedText);
                        }
                        
                        if (data.done) {
                            console.log('Streaming complete!');
                        }
                    } catch (e) {
                        console.error('Parse error:', e, 'line:', line);
                    }
                }
            }
        }
    } catch (err) {
        console.error('Chatbot error:', err);
        responseDiv.className = 'error';
        responseDiv.innerHTML = '<strong>⚠️ Error:</strong> ' + err.message;
    }

    generateBtn.disabled = false;
    generateBtn.textContent = 'Generate';
});

function formatMarkdown(text) {
    let html = text
        .replace(/^### (.*$)/gm, '<h3>$1</h3>')
        .replace(/^## (.*$)/gm, '<h2>$1</h2>')
        .replace(/^# (.*$)/gm, '<h1>$1</h1>')
        .replace(/\\*\\*(.*?)\\*/g, '<strong>$1</strong>')
        .replace(/\\*(.*?)\\*/g, '<em>$1</em>')
        .replace(/`([^`]+)`/g, '<code>$1</code>')
        .replace(/\\n\\n([^\\-])/g, '<br>$1')
        .replace(/^- (.*$)/gm, '<ul><li>$1</li></ul>');
    return html;
}
'''

@app.get("/", response_class=HTMLResponse)
def read_root():
    from fastapi.responses import Response
    
    html = '''<!DOCTYPE html>
<html>
<head>
    <title>Local LLM Chatbot</title>
    <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate" />
    <meta http-equiv="Pragma" content="no-cache" />
    <meta http-equiv="Expires" content="0" />
    <style>
        * { box-sizing: border-box; }
        body { font-family: Arial, sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; line-height: 1.6; }
        h1 { color: #333; border-bottom: 2px solid #007bff; padding-bottom: 10px; }
        .models { background: #e9ecef; padding: 15px; border-radius: 5px; margin: 15px 0; }
        .models code { background: #007bff; color: white; padding: 3px 8px; border-radius: 3px; margin-right: 5px; }
        form { margin: 20px 0; }
        textarea { width: 100%; padding: 15px; font-size: 16px; border: 2px solid #ddd; border-radius: 5px; min-height: 120px; resize: vertical; font-family: inherit; }
        textarea:focus { outline: none; border-color: #007bff; }
        select { padding: 12px 15px; font-size: 15px; border: 2px solid #ddd; border-radius: 5px; margin-right: 10px; cursor: pointer; }
        select:focus { outline: none; border-color: #007bff; }
        button { padding: 12px 30px; font-size: 16px; background-color: #007bff; color: white; border: none; border-radius: 5px; cursor: pointer; transition: background-color 0.3s; }
        button:hover { background-color: #0056b3; }
        button:disabled { background-color: #ccc; cursor: not-allowed; }
        #response { margin-top: 20px; padding: 20px; background-color: #f8f9fa; border-radius: 5px; min-height: 50px; border-left: 4px solid #007bff; }
        #response:empty { display: none; }
        .loading { color: #666; font-style: italic; }
        .stats { font-size: 12px; color: #666; margin-top: 10px; }
        .error { background-color: #f8d7da; color: #721c24; border-left-color: #dc3545; }
        pre { background: #1e1e1e; color: #d4d4d4; padding: 15px; overflow-x: auto; border-radius: 5px; }
        code { background: #e9ecef; padding: 2px 6px; border-radius: 3px; font-size: 14px; }
        pre code { background: none; padding: 0; }
        h2, h3, h4 { color: #333; margin-top: 20px; }
        ul, ol { padding-left: 25px; }
        table { border-collapse: collapse; width: 100%; margin: 15px 0; }
        th, td { border: 1px solid #ddd; padding: 12px; text-align: left; }
        th { background-color: #f2f2f2; font-weight: bold; }
        tr:nth-child(even) { background-color: #f9f9f9; }
        p { margin: 10px 0; }
        blockquote { border-left: 4px solid #007bff; padding-left: 15px; color: #666; margin: 15px 0; }
        /* Debug mode - show all errors */
        body::after { content: "Chatbot debug mode enabled - check console (F12)"; position: fixed; bottom: 0; right: 0; background: #333; color: #fff; padding: 5px 10px; font-size: 12px; }
    </style>
</head>
<body>
    <h1>✨ Local LLM Chatbot</h1>
    <div class="models">
        <strong>Available Models:</strong> 
        <code>qwen3.5:35b</code>
        <code>glm-4.7-flash</code>
        <code>qwen3-vl:32b</code>
        <code>nomic-embed-text</code>
    </div>
    <form id="chat-form">
        <select id="model-select" required>
            <option value="qwen3.5:35b">qwen3.5:35b</option>
            <option value="glm-4.7-flash">glm-4.7-flash</option>
            <option value="qwen3-vl:32b">qwen3-vl:32b</option>
            <option value="nomic-embed-text">nomic-embed-text</option>
        </select>
        <textarea id="prompt" placeholder="Type your message here... (e.g., What is artificial intelligence?)"></textarea><br><br>
        <button type="submit" id="generate-btn">Generate</button>
    </form>
    <div id="response"></div>
    <div class="stats">Response will appear below as it generates...</div>
    
    <script>
        """
    </script>
    <script>
        ''' + CHAT_SCRIPT + '''
    </script>
    
    <script>
        console.log('Chatbot page loaded successfully!');
        console.log('Chat API endpoint: /generate-stream');
    </script>
</body>
</html>'''
    
    response = HTMLResponse(content=html)
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)