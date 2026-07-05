# 🥗 NutriSage — AI-Powered Nutrition Agent

> **IBM Watsonx.ai · Granite Models · Flask · Bootstrap 5**  
> A full-stack AI nutrition assistant with chat UI, meal planner, BMI calculator, calorie tracker, and family profile support.

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🤖 AI Chat | Real-time chat with IBM Granite model via Watsonx.ai |
| 🍽️ Meal Planner | AI-generated 1–7 day Indian / global meal plans |
| ⚖️ BMI Calculator | Instant BMI with category, advice, and ideal weight |
| 🔥 Calorie Planner | Mifflin-St Jeor BMR/TDEE with macro breakdown |
| 👨‍👩‍👧 Family Profiles | Add family members, get personalized nutrition plans |
| 🌙 Dark Mode | System-aware + toggle dark/light theme |
| 📱 Mobile Responsive | Bootstrap 5 + custom CSS, works on all screen sizes |
| 🇮🇳 Indian Food Focus | Prioritizes Indian ingredients, recipes & meal patterns |
| 🔧 `AGENT_INSTRUCTIONS` | Easy customization block at top of `app.py` |

---

## 🗂️ Project Structure

```
Nutrition/
├── app.py                  # Flask backend + Watsonx.ai integration + AGENT_INSTRUCTIONS
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── .env                    # Your credentials (DO NOT commit)
├── .gitignore
├── README.md
└── templates/
    └── index.html          # Full-stack frontend (Bootstrap 5, dark mode, chat UI)
```

---

## 🚀 Quick Start

### 1. Prerequisites

- Python 3.10+
- IBM Cloud account (free tier works)
- IBM Watsonx.ai project

### 2. Clone / Download

```bash
cd "C:\Users\MANIKANTA\Downloads\Nutrition"
```

### 3. Create Virtual Environment

```bash
# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment

```bash
# Windows
copy .env.example .env

# macOS / Linux
cp .env.example .env
```

Now edit `.env` with your credentials:

```env
IBM_API_KEY=your_ibm_cloud_api_key_here
IBM_PROJECT_ID=your_watsonx_project_id_here
IBM_URL=https://us-south.ml.cloud.ibm.com
WATSONX_MODEL=ibm/granite-13b-chat-v2
FLASK_SECRET_KEY=your-random-secret-string
```

### 6. Run the Application

```bash
python app.py
```

Open **http://localhost:5000** in your browser. ✅

---

## 🔑 Getting IBM Watsonx.ai Credentials

### IBM API Key
1. Go to [https://cloud.ibm.com/iam/apikeys](https://cloud.ibm.com/iam/apikeys)
2. Click **Create an IBM Cloud API key**
3. Copy and save it immediately — it's shown only once

### IBM Watsonx Project ID
1. Go to [https://dataplatform.cloud.ibm.com/](https://dataplatform.cloud.ibm.com/)
2. Open or create a **Watsonx.ai project**
3. Go to **Manage → General** tab
4. Copy the **Project ID**

### Supported Granite Models (set in `.env`)
| Model ID | Description |
|----------|-------------|
| `ibm/granite-13b-chat-v2` | ✅ Recommended — balanced quality & speed |
| `ibm/granite-3-8b-instruct` | Faster, lighter responses |
| `ibm/granite-20b-multilingual` | Multilingual support |

---

## 🔧 Customizing Agent Behavior (`AGENT_INSTRUCTIONS`)

Open `app.py` and edit the `AGENT_INSTRUCTIONS` section and `SYSTEM_PROMPT` at the top of the file.

```python
# Change tone
agent_tone = "motivational"   # friendly | clinical | motivational | strict

# Change diet specializations
agent_diet_focus = ["vegetarian", "diabetic", "Indian traditional"]

# Change Indian food preferences
preferred_indian_foods = ["Dal Tadka", "Khichdi", "Idli-Sambar", ...]

# Safety rules
always_recommend_doctor = True
avoid_crash_diet_advice = True
```

Modify `SYSTEM_PROMPT` to completely change the agent's persona, language, and behavior.

---

## 🌐 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/` | Main application (HTML) |
| `POST` | `/api/chat` | Send message to AI agent |
| `POST` | `/api/bmi` | Calculate BMI |
| `POST` | `/api/calories` | Calculate TDEE & macros |
| `POST` | `/api/meal-plan` | Generate AI meal plan |
| `POST` | `/api/family-plan` | Generate family nutrition plan |
| `POST` | `/api/clear-chat` | Clear conversation history |
| `GET`  | `/api/health` | Health check / status |

### Example API Call

```bash
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Suggest a healthy Indian breakfast under 400 calories.", "profile": {"name": "Rahul", "age": 30, "goal": "weight loss"}}'
```

---

## 🚢 Deployment

### Option A: Gunicorn (Linux / macOS Production)

```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Option B: IBM Cloud Code Engine

```bash
# Install IBM Cloud CLI, then:
ibmcloud login
ibmcloud ce project create --name nutrisage
ibmcloud ce application create \
  --name nutrisage-app \
  --image icr.io/YOUR_REGISTRY/nutrisage:latest \
  --port 5000 \
  --env IBM_API_KEY=xxx \
  --env IBM_PROJECT_ID=xxx
```

### Option C: Docker

```dockerfile
# Dockerfile (create manually)
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

```bash
docker build -t nutrisage .
docker run -p 5000:5000 --env-file .env nutrisage
```

### Option D: Railway / Render (Free Cloud)

1. Push code to GitHub (without `.env`!)
2. Connect repo to [Railway](https://railway.app) or [Render](https://render.com)
3. Add environment variables in the dashboard
4. Deploy — it auto-detects Python/Flask

---

## 🛡️ Security Notes

- **Never commit `.env`** to version control — it's in `.gitignore`
- Use a strong random `FLASK_SECRET_KEY` in production
- Set `FLASK_DEBUG=false` in production
- Consider rate-limiting the `/api/chat` endpoint in production

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| `Authentication error` | Check `IBM_API_KEY` in `.env` — regenerate at cloud.ibm.com/iam/apikeys |
| `Project not found` | Verify `IBM_PROJECT_ID` in Watsonx.ai project settings |
| `Model not found` | Check `WATSONX_MODEL` value — see supported models above |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` in your venv |
| Port in use | Change `PORT=5001` in `.env` |

---

## 📄 License

MIT License — Free to use, modify, and distribute.

---

<p align="center">Made with ❤️ using IBM Watsonx.ai · Granite · Flask</p>
