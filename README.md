# FINDIT AI — Lost & Found Detective

A one-day hackathon MVP: responsive React PWA + FastAPI + SQLite.

## Requirements
- Python 3.10+
- Node.js 18+

## Run the backend
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload
```
Backend: http://127.0.0.1:8000  
API docs: http://127.0.0.1:8000/docs

## Run the frontend (new terminal)
```bash
cd frontend
npm install
npm run dev
```
Open the local URL printed by Vite. Usually http://localhost:5173

## Mobile testing
For a real phone on the same Wi-Fi, run Vite with `npm run dev -- --host 0.0.0.0` and open the LAN URL shown by Vite. Update `API` in `src/App.jsx` to `http://YOUR_COMPUTER_LAN_IP:8000`. Allow the backend port through your local firewall if needed.

## Included
- Lost and found report forms, optional photo upload
- SQLite persistence and uploaded image storage
- Match ranking with transparent weighted text/category/location/date similarity
- Basic private-clue verification endpoint
- Responsive mobile-first layout and PWA manifest
- Demo records shown when the backend is empty or offline

## Honest MVP limitations / next steps
- The matching engine is explainable keyword similarity, not a trained vision model. Uploaded images are stored and displayed but are not yet analyzed by a vision model.
- Email/SMS notifications are represented by the in-app match center; connect a notification provider for real delivery.
- The verification check is a prototype signal, not proof of identity. Do not expose private clues. Arrange handover in a staffed public location and confirm ownership safely.
- For production: authentication, rate limits, moderation, secure contact relay, image embeddings (CLIP), semantic text embeddings, audit logs, and consent-based notifications are required.


## FINDIT AI Detective UI refresh
The frontend now includes a cinematic detective-network entry screen, a graphite/teal visual system, animated radar elements, responsive layouts, and a dark/light theme switch in the top bar. The selected theme is saved in browser local storage; the intro screen is shown once per browser tab session.

The original API contract and backend are preserved. Start the FastAPI backend and Vite frontend using the commands above.
