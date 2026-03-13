# Google Calendar Setup

FocusPulse can sync your Google Calendar to enhance focus gating decisions
(e.g., don't gate during meetings, boost score during scheduled "deep work" blocks).

## Steps

### 1. Create a Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or use an existing one)
3. Enable the **Google Calendar API**:
   - Navigate to APIs & Services → Library
   - Search for "Google Calendar API"
   - Click Enable

### 2. Create OAuth2 Credentials

1. Navigate to APIs & Services → Credentials
2. Click **Create Credentials** → OAuth client ID
3. Application type: **Desktop app**
4. Download the JSON credentials file

### 3. Authorize and Get Refresh Token

```bash
pip install google-auth-oauthlib google-api-python-client

python - <<'EOF'
from google_auth_oauthlib.flow import InstalledAppFlow
import json

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]
flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
creds = flow.run_local_server(port=0)

with open("calendar_token.json", "w") as f:
    f.write(creds.to_json())
print("Token saved to calendar_token.json")
EOF
```

### 4. Configure FocusPulse

In your `.env`:
```env
GOOGLE_CALENDAR_CREDENTIALS=/path/to/calendar_token.json
GOOGLE_CALENDAR_ID=primary
CALENDAR_SYNC_INTERVAL_MIN=15
```

### 5. Trigger Initial Sync

```bash
curl -X POST http://localhost:8000/api/calendar/sync
```

## Focus Block Detection

FocusPulse automatically detects "deep work" calendar blocks when the event title contains:
- "focus", "deep work", "no meetings", "heads down", "dnd"

During these blocks, the notification gate threshold is automatically lowered (more aggressive gating).

Events with "meeting", "sync", "standup", "call", "interview", "1:1" in the title are flagged as meetings — gating is disabled during meetings.
