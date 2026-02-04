#!/usr/bin/env python3
"""
nvidia-ai - Use NVIDIA API for AI models (Kimi K2.5, etc.)
Securely stores API key and provides easy interface
"""
import sys
import json
import os
from pathlib import Path
import requests

CONFIG_FILE = Path(__file__).parent / "config.json"

def load_config():
    """Load config with API key"""
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {"api_key": ""}

def save_config(config):
    """Save config securely"""
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=2)
    # Restrict permissions
    os.chmod(CONFIG_FILE, 0o600)

def set_api_key(key):
    """Store API key securely"""
    config = load_config()
    config["api_key"] = key
    save_config(config)
    print("✅ API key saved securely")
    print("   File permissions restricted to owner only")

def chat(message, model="moonshotai/kimi-k2.5", stream=True, thinking=True):
    """Send chat request to NVIDIA API"""
    config = load_config()
    api_key = config.get("api_key")
    
    if not api_key:
        print("❌ No API key set. Run: nvidia-ai set-key YOUR_KEY")
        sys.exit(1)
    
    invoke_url = "https://integrate.api.nvidia.com/v1/chat/completions"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "text/event-stream" if stream else "application/json",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": message}],
        "max_tokens": 16384,
        "temperature": 1.00,
        "top_p": 1.00,
        "stream": stream,
    }
    
    if thinking:
        payload["chat_template_kwargs"] = {"thinking": True}
    
    try:
        print(f"🤖 Sending to {model}...")
        print("")
        
        response = requests.post(invoke_url, headers=headers, json=payload, stream=stream)
        response.raise_for_status()
        
        if stream:
            full_response = ""
            for line in response.iter_lines():
                if line:
                    line_text = line.decode('utf-8')
                    if line_text.startswith('data: '):
                        try:
                            data = json.loads(line_text[6:])
                            if 'choices' in data and len(data['choices']) > 0:
                                delta = data['choices'][0].get('delta', {})
                                if 'content' in delta:
                                    content = delta['content']
                                    full_response += content
                                    print(content, end='', flush=True)
                        except:
                            pass
            print("")  # New line at end
            return full_response
        else:
            result = response.json()
            content = result['choices'][0]['message']['content']
            print(content)
            return content
            
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 401:
            print("❌ Invalid API key. Please check your key.")
        else:
            print(f"❌ API Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

def list_models():
    """List available models"""
    models = {
        "moonshotai/kimi-k2.5": "Kimi K2.5 - High performance",
        "meta/llama-3.1-405b-instruct": "Llama 3.1 405B - Meta's largest",
        "nvidia/nemotron-4-340b-instruct": "Nemotron 4 340B - NVIDIA's model"
    }
    
    print("🤖 Available Models:")
    for model_id, description in models.items():
        print(f"  {model_id}")
        print(f"    {description}")
        print()

def main():
    if len(sys.argv) < 2:
        print("🤖 NVIDIA AI - Use Kimi and other models via NVIDIA API")
        print("")
        print("Usage:")
        print(f"  {sys.argv[0]} set-key <api_key>     # Store API key")
        print(f"  {sys.argv[0]} chat '<message>'      # Send chat message")
        print(f"  {sys.argv[0]} chat-file <file>      # Chat with file content")
        print(f"  {sys.argv[0]} models                # List available models")
        print("")
        print("Examples:")
        print(f'  {sys.argv[0]} set-key nvapi-xxxxx')
        print(f'  {sys.argv[0]} chat "Explain quantum computing"')
        print(f'  {sys.argv[0]} chat "Write a Python function" --no-stream')
        print(f'  {sys.argv[0]} chat "Help me" --model meta/llama-3.1-405b-instruct')
        sys.exit(0)
    
    command = sys.argv[1]
    
    if command == "set-key":
        if len(sys.argv) < 3:
            print("❌ Missing API key")
            sys.exit(1)
        set_api_key(sys.argv[2])
    
    elif command == "chat":
        if len(sys.argv) < 3:
            print("❌ Missing message")
            sys.exit(1)
        
        message = sys.argv[2]
        stream = "--no-stream" not in sys.argv
        thinking = "--no-thinking" not in sys.argv
        
        # Check for model override
        model = "moonshotai/kimi-k2.5"
        for i, arg in enumerate(sys.argv):
            if arg == "--model" and i + 1 < len(sys.argv):
                model = sys.argv[i + 1]
        
        chat(message, model, stream, thinking)
    
    elif command == "chat-file":
        if len(sys.argv) < 3:
            print("❌ Missing file path")
            sys.exit(1)
        
        file_path = sys.argv[2]
        try:
            with open(file_path) as f:
                content = f.read()
            
            message = f"Analyze this file:\n\n```\n{content}\n```"
            chat(message)
        except Exception as e:
            print(f"❌ Error reading file: {e}")
            sys.exit(1)
    
    elif command == "models":
        list_models()
    
    else:
        print(f"❌ Unknown command: {command}")
        sys.exit(1)

if __name__ == "__main__":
    main()
