from flask import Flask, jsonify, request
import threading
import scratchattach as sa
import time
import os
import warnings
import queue
from website_and_encode import decode_numbers_to_string as dns
from website_and_encode import encode_string_to_numbers as esn

#make sure to do `pip install pyopenssl`

warnings.filterwarnings('ignore', category=sa.LoginDataWarning)

from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)

speech_queue = queue.Queue()

status = ['<span style="color:gold">Booting...</span>']
def log(msg, color="grey"):
    global status
    status.append(f'<span style="color:{color}">{msg}</span>')

@app.route('/')
def home():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>cloudstream</title>
        <style>
            body { background-color: #1e1e1e; color: #d4d4d4; font-family: monospace; padding: 20px; }
            #logs { font-size: 22px; white-space: pre-wrap; word-wrap: break-word; height: 300px; overflow-y: auto; border: 1px solid #444; padding: 10px; margin-top: 10px;}
            button { background-color: #4CAF50; color: white; padding: 10px 20px; border: none; cursor: pointer; font-size: 16px; margin-bottom: 10px;}
            button.recording { background-color: #f44336; }
        </style>
    </head>
    <body>
        <button id="mic-btn" onclick="toggleMic()">Start Listening</button>
        <div id="status-text">Microphone off.</div>
        <div id="logs">Loading logs...</div>
        
        <script>
            function fetchLogs() {
                fetch('/raw_logs')
                    .then(response => response.text())
                    .then(data => {
                        const logDiv = document.getElementById('logs');
                        const isScrolledToBottom = logDiv.scrollHeight - logDiv.clientHeight <= logDiv.scrollTop + 1;
                        logDiv.innerHTML = data;
                        if(isScrolledToBottom) {
                            logDiv.scrollTop = logDiv.scrollHeight;
                        }
                    });
            }
            fetchLogs();
            setInterval(fetchLogs, 1000);

            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            let recognition;
            let isListening = false;

            if (SpeechRecognition) {
                recognition = new SpeechRecognition();
                recognition.continuous = true; 
                recognition.interimResults = false; 

                recognition.onresult = function(event) {
                    const transcript = event.results[event.results.length - 1][0].transcript.trim();
                    console.log("Heard:", transcript);
                    
                    fetch('/speech', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ text: transcript })
                    });
                };

                recognition.onerror = function(event) {
                    console.error("Speech recognition error", event.error);
                };
            } else {
                document.getElementById('status-text').innerText = "Speech Recognition not supported in this browser. Use Chrome/Edge.";
            }

            function toggleMic() {
                if (!SpeechRecognition) return;
                const btn = document.getElementById('mic-btn');
                const statusTxt = document.getElementById('status-text');

                if (!isListening) {
                    recognition.start();
                    btn.innerText = "Stop Listening";
                    btn.classList.add("recording");
                    statusTxt.innerText = "Listening... Speak into your microphone.";
                    isListening = true;
                } else {
                    recognition.stop();
                    btn.innerText = "Start Listening";
                    btn.classList.remove("recording");
                    statusTxt.innerText = "Microphone off.";
                    isListening = false;
                }
            }
        </script>
    </body>
    </html>
    """

@app.route('/raw_logs')
def raw_logs():
    return "<br>".join(status[-150:])

@app.route('/speech', methods=['POST'])
def receive_speech():
    data = request.get_json()
    if data and 'text' in data:
        spoken_text = data['text']
        log(f'Heard: "{spoken_text}"', "cyan")
        speech_queue.put(spoken_text)
        return jsonify({"status": "success"}), 200
    return jsonify({"status": "error"}), 400

def run_bot():
    try_ = 0
    while True:
        if try_ != 0:
            log("Reconnecting executor...", "gold")
        try:
            try:
                session = sa.login(os.getenv("SCRATCH_USER"), os.getenv("SCRATCH_PASS"))
                log("Executor login successful.", "gold")
            except:
                log("Executor falling back to Session ID...", "red")
                session = sa.login_by_id(os.getenv("SC_SESS_ID"))
            
            cloud = session.connect_cloud(project_id="1363921227")
            log("Cloud Connection Ready", "lime")
            
            while True:
                try:
                    spoken_text = speech_queue.get(timeout=1)[:128]
                    
                    log(f"Processing speech: {spoken_text}", "magenta")
                    
                    encoded_text = esn(spoken_text)
                    
                    cloud.set_var("line", encoded_text)
                    
                    cloud.set_var("next line", 1)
                    time.sleep(0.2)
                    cloud.set_var("next line", 0)
                    
                    log("Scratch cloud vars updated successfully.", "lime")
                    
                except queue.Empty:
                    pass
                
        except Exception as e:
            import traceback
            traceback.print_exc()
            try_ += 1
            log(f'Bot errored: "{e}", try #{try_}', "red")
            time.sleep(3)
            
threading.Thread(target=run_bot, daemon=True).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=11305, ssl_context="adhoc")