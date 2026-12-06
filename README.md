# ChatBot — Personal AI Assistant (starter)

A beginner-friendly, expandable AI workspace. This is **Phase 1**: chat UI, persistent conversation history, manually managed long-term memories, project tracker, and starter module pages.

## What is included
- Browser-based dashboard
- FastAPI backend
- SQLite conversation history and saved memories
- Project tracker
- Ollama local-model support
- Optional OpenAI-compatible hosted provider
- Docker and Render deployment configuration

## Requirements
- Windows 10/11, macOS or Linux
- Python 3.11 or newer
- Internet for installing packages and (if chosen) hosted AI
- For local AI: install Ollama and choose a model your computer can run

## Windows setup (beginner steps)

1. Extract the ZIP file to a folder such as `C:\ChatBot`.
2. Install Python from https://www.python.org/downloads/ and enable **Add Python to PATH**.
3. Open the extracted folder in VS Code.
4. In VS Code, choose **Terminal → New Terminal**.
5. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use Command Prompt terminal and run:
   ```bat
   .venv\Scripts\activate.bat
   ```

6. Install dependencies:
   ```powershell
   python -m pip install -r requirements.txt
   ```

7. Install Ollama from https://ollama.com/download and open it.
8. In a terminal, download a starter model:
   ```powershell
   ollama pull llama3.2:3b
   ```
   Model performance depends on your system RAM and GPU. If this model is too large or slow, choose a smaller compatible model.
9. Start the web application:
   ```powershell
   python -m uvicorn app.main:app --reload
   ```
10. Open this address in Chrome:
    **http://127.0.0.1:8000**

Keep the terminal running while using the local website. This is your first working URL. It works on that computer only.

## Hosted AI instead of local Ollama (optional)

A hosted AI provider needs its own account and may charge for usage. Never publish your API key in frontend JavaScript or commit it to Git.

1. Copy `.env.example` to `.env`.
2. Set `AI_PROVIDER=openai` and set `OPENAI_API_KEY` to your secret key.
3. Set the desired model in `OPENAI_MODEL`.
4. Restart the server.

The application loads settings from a local `.env` file (using `python-dotenv`) or from environment variables. Do not upload `.env` or share your API key.

PowerShell example for the current terminal:
```powershell
$env:AI_PROVIDER="openai"
$env:OPENAI_API_KEY="your-secret-key"
$env:OPENAI_MODEL="gpt-4o-mini"
python -m uvicorn app.main:app --reload
```

## Test the application

With the server running, open another terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
```

Expected result includes `"status": "ok"`.

Test the project API:
```powershell
Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8000/api/projects `
  -ContentType "application/json" `
  -Body '{"name":"My first project","description":"Testing ChatBot"}'
```

Open `/api/docs` in your browser to inspect and test the backend API.

## Online deployment

The included `render.yaml` and `Dockerfile` provide a starting point for deployment on Render:

1. Create a GitHub repository and push this project (do not include `.env`).
2. Create a Render account and connect the repository.
3. Deploy using the included Blueprint configuration.
4. Add your hosted AI provider key as a secret environment variable in Render.
5. Wait for deployment. Render will provide a public HTTPS URL.

Important:
- The `render.yaml` configuration uses a paid persistent disk plan. Confirm current hosting prices before deploying.
- The hosted service uses a hosted AI provider by default. A local Ollama process on your laptop is not automatically accessible to the public internet.
- SQLite persistence depends on the mounted disk. Back up important data.
- Add authentication, rate limits, HTTPS enforcement and privacy controls before allowing other people to use the site.

## Memory behaviour

This version stores all chat messages in SQLite and allows you to manually save memories in the Memory section. Saved memories are included in the AI prompt. It does not yet automatically extract facts from conversations. That is a later milestone, because automatic memory should have review, edit and delete controls.

## Roadmap

- Phase 1: foundation (this starter)
- Phase 2: automatic, user-controlled memory; conversation search; authentication
- Phase 3: assignment and language-learning tools
- Phase 4: coding and SQL learning workspaces
- Phase 5: Microsoft 365 learning centre
- Phase 6: website generation with isolated previews and downloadable project archives
- Phase 7: Three.js 3D workspace and model export
- Phase 8: production deployment, security, backups and custom domain

## Security notes
This starter does not execute user-generated code. Do not add unrestricted code execution to a public server. A code runner needs a separate isolated sandbox with strict resource limits and network restrictions. Keep API keys server-side.
