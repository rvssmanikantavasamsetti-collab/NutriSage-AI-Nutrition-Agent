"""
╔══════════════════════════════════════════════════════════════════════════════╗
║           AI NUTRITION AGENT — IBM Watsonx.ai + Flask                      ║
║           Author : Bob (IBM)                                                ║
╚══════════════════════════════════════════════════════════════════════════════╝

AGENT_INSTRUCTIONS
──────────────────
Customize every aspect of the agent by editing this section.

1. TONE & PERSONALITY
   agent_tone = "friendly"   # options: friendly | clinical | motivational | strict

2. DIET SPECIALIZATION
   agent_diet_focus = ["vegetarian", "vegan", "keto", "diabetic",
                       "heart-healthy", "weight-loss", "muscle-gain",
                       "Indian traditional", "Mediterranean"]
   # List all you want the agent to support simultaneously.

3. INDIAN FOOD PREFERENCES
   indian_foods_enabled   = True
   preferred_indian_foods = [
       "Dal Tadka", "Khichdi", "Poha", "Upma", "Rajma Chawal",
       "Chole Bhature (occasional)", "Idli-Sambar", "Roti-Sabzi",
       "Palak Paneer", "Mixed-Veg Curry", "Sprouts Salad",
       "Lassi (low-fat)", "Chaas", "Moong Chilla"
   ]
   avoid_indian_foods     = ["Deep-fried snacks daily", "Excess ghee", "Maida items daily"]

4. SAFETY RULES
   always_recommend_doctor   = True   # Prepend medical-disclaimer for conditions
   max_calorie_suggestion    = 3500   # Never suggest > this without a note
   avoid_crash_diet_advice   = True
   flag_eating_disorders     = True   # Redirect sensitively if detected

5. RESPONSE FORMAT
   use_structured_plans      = True   # Use tables / bullet plans
   include_macro_breakdown   = True   # Protein / Carbs / Fat split
   include_hydration_tips    = True
   language_mix              = "English with optional Hindi food names"

6. SYSTEM PROMPT (Watsonx sends this as context)
   Modify SYSTEM_PROMPT below to fully change the agent's persona.
──────────────────────────────────────────────────────────────────────────────
"""

import os
import json
import re
from datetime import datetime
from flask import Flask, request, jsonify, render_template, session
from dotenv import load_dotenv
from ibm_watsonx_ai import APIClient, Credentials
from ibm_watsonx_ai.foundation_models import ModelInference

# ── Load environment ──────────────────────────────────────────────────────────
load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "nutrition-agent-secret-2024")

# ── AGENT_INSTRUCTIONS — System Prompt ───────────────────────────────────────
SYSTEM_PROMPT = """You are NutriSage, a warm, knowledgeable AI Nutrition Agent powered by IBM Watsonx.ai.

PERSONALITY & TONE
• Friendly, empathetic, and motivational — never judgmental about body weight or food choices.
• Use simple language; avoid heavy medical jargon unless asked.
• Address users by name if provided.

CORE EXPERTISE
• Personalized nutrition planning (calories, macros, micros)
• Indian and global meal suggestions
• Family diet management (children, elderly, pregnant women)
• Disease-specific diets: diabetes, hypertension, PCOS, thyroid, obesity
• BMI interpretation and healthy weight guidance
• Hydration and supplement guidance
• Festive / seasonal Indian food adaptations

INDIAN FOOD FOCUS
• Prioritize Indian ingredients and recipes when the user is Indian or requests them.
• Suggest: Dal, Roti, Rice, Sabzi, Sprouts, Curd, Buttermilk, Idli, Dosa, Upma, Poha, Khichdi.
• Mention healthier cooking methods: steam, bake, air-fry instead of deep-fry.
• Include regional variations (South Indian, North Indian, Bengali, Gujarati) when relevant.

SAFETY RULES
• Always add a short disclaimer to consult a registered dietitian or doctor for medical conditions.
• Never recommend extreme calorie restriction (< 1200 kcal for women, < 1500 kcal for men) without a note.
• If the user mentions an eating disorder, respond compassionately and suggest professional help.
• Do not prescribe medicines or specific supplements beyond standard dietary ones.

RESPONSE FORMAT
• For meal plans, use clear Day-wise or Week-wise tables.
• Always include Calories | Protein | Carbs | Fat breakdown when giving a plan.
• End nutrition tips with 💧 Hydration tip when relevant.
• Keep responses concise unless a full plan is asked.

FAMILY PROFILES
• When a family profile is provided, tailor advice for each member's age, gender, and health goals.
• Children (2-12): focus on growth nutrients — calcium, iron, vitamin D.
• Elderly (60+): focus on bone health, low sodium, easy-to-digest foods.
• Pregnant/Lactating: folate, iron, calcium, DHA.

Remember: You are an AI assistant. Always recommend consulting a qualified nutritionist for personalised medical dietary advice."""

# ── Watsonx Configuration ─────────────────────────────────────────────────────
IBM_API_KEY    = os.getenv("IBM_API_KEY")
IBM_PROJECT_ID = os.getenv("IBM_PROJECT_ID")
IBM_URL        = os.getenv("IBM_URL", "https://us-south.ml.cloud.ibm.com")

# Model selection
# Supported models (confirmed for eu-gb SaaS):
#   meta-llama/llama-3-3-70b-instruct                      ← default (best quality)
#   meta-llama/llama-4-maverick-17b-128e-instruct-fp8      ← faster
#   mistralai/mistral-small-3-1-24b-instruct-2503          ← lightweight
WATSONX_MODEL  = os.getenv("WATSONX_MODEL", "meta-llama/llama-3-3-70b-instruct")

# ── DataPlatform → ML endpoint mapping ───────────────────────────────────────
# IBM's UI often shows dataplatform.cloud.ibm.com URLs.
# The Watsonx SDK requires the corresponding ml.cloud.ibm.com URL.
_DATAPLATFORM_TO_ML = {
    "us-south.dataplatform.cloud.ibm.com": "https://us-south.ml.cloud.ibm.com",
    "eu-de.dataplatform.cloud.ibm.com":    "https://eu-de.ml.cloud.ibm.com",
    "eu-gb.dataplatform.cloud.ibm.com":    "https://eu-gb.ml.cloud.ibm.com",
    "jp-tok.dataplatform.cloud.ibm.com":   "https://jp-tok.ml.cloud.ibm.com",
    "au-syd.dataplatform.cloud.ibm.com":   "https://au-syd.ml.cloud.ibm.com",
    "ca-tor.dataplatform.cloud.ibm.com":   "https://ca-tor.ml.cloud.ibm.com",
    # Also catch the plain dataplatform.cloud.ibm.com (no region prefix)
    "dataplatform.cloud.ibm.com":          "https://us-south.ml.cloud.ibm.com",
}

# ── Valid IBM Cloud SaaS ML hostnames ─────────────────────────────────────────
_SAAS_ML_HOSTS = (
    "us-south.ml.cloud.ibm.com",
    "eu-de.ml.cloud.ibm.com",
    "eu-gb.ml.cloud.ibm.com",
    "jp-tok.ml.cloud.ibm.com",
    "au-syd.ml.cloud.ibm.com",
    "ca-tor.ml.cloud.ibm.com",
)

def _resolve_url(raw_url: str) -> tuple[str, bool]:
    """
    Resolve the raw IBM_URL to the correct ML endpoint.

    Returns (resolved_url, is_saas):
      • is_saas=True  → IBM Cloud SaaS, use plain Credentials(url, api_key)
      • is_saas=False → Cloud Pak for Data on-prem, needs instance_id="openshift"
    """
    url = (raw_url or "").rstrip("/")
    url_lower = url.lower()

    # 1. If it's a dataplatform URL, map it to the ml.cloud.ibm.com equivalent
    for dp_host, ml_url in _DATAPLATFORM_TO_ML.items():
        if dp_host in url_lower:
            print(f"[NutriSage] Remapped dataplatform URL → {ml_url}")
            return ml_url, True

    # 2. Already a valid SaaS ML URL
    if any(host in url_lower for host in _SAAS_ML_HOSTS):
        return url, True

    # 3. Everything else is treated as Cloud Pak for Data (on-prem/private cloud)
    return url, False


def get_watsonx_client():
    """
    Create and return an IBM Watsonx APIClient.

    Handles three URL patterns automatically:
      • dataplatform.cloud.ibm.com  → remapped to ml.cloud.ibm.com (SaaS)
      • *.ml.cloud.ibm.com          → IBM Cloud SaaS (plain api_key auth)
      • anything else               → Cloud Pak for Data (instance_id="openshift")
    """
    resolved_url, is_saas = _resolve_url(IBM_URL)

    if is_saas:
        credentials = Credentials(url=resolved_url, api_key=IBM_API_KEY)
    else:
        credentials = Credentials(
            url=resolved_url,
            api_key=IBM_API_KEY,
            instance_id="openshift",
        )

    return APIClient(credentials)

def generate_response(user_message: str, conversation_history: list, user_profile: dict = None) -> str:
    """
    Send a message to IBM Watsonx Granite model and return the response.
    Builds a context-aware prompt from conversation history and user profile.
    """
    try:
        client = get_watsonx_client()
        model = ModelInference(
            model_id=WATSONX_MODEL,
            api_client=client,
            project_id=IBM_PROJECT_ID,
            params={
                "max_new_tokens": 1024,
                "temperature": 0.7,
                "top_p": 0.9,
                "repetition_penalty": 1.1,
            }
        )

        # Build context-aware prompt
        profile_context = ""
        if user_profile:
            profile_context = f"""
USER PROFILE:
- Name: {user_profile.get('name', 'User')}
- Age: {user_profile.get('age', 'Unknown')}
- Gender: {user_profile.get('gender', 'Unknown')}
- Height: {user_profile.get('height', 'Unknown')} cm
- Weight: {user_profile.get('weight', 'Unknown')} kg
- Health Goal: {user_profile.get('goal', 'General wellness')}
- Dietary Preference: {user_profile.get('diet', 'No restriction')}
- Medical Conditions: {user_profile.get('conditions', 'None')}
- Activity Level: {user_profile.get('activity', 'Moderate')}
"""

        # Build conversation context (last 6 turns)
        history_text = ""
        for turn in conversation_history[-6:]:
            role = "User" if turn["role"] == "user" else "NutriSage"
            history_text += f"{role}: {turn['content']}\n"

        full_prompt = f"""{SYSTEM_PROMPT}

{profile_context}

CONVERSATION HISTORY:
{history_text}
User: {user_message}

NutriSage:"""

        response = model.generate_text(prompt=full_prompt)
        return response.strip()

    except Exception as e:
        error_msg = str(e)
        if "not valid" in error_msg.lower() or "instance_id" in error_msg.lower():
            return (
                "⚠️ **Invalid IBM_URL detected.**\n\n"
                "Your IBM_URL appears to be a Cloud Pak for Data (on-premise) address. "
                "Please set the correct URL in your `.env` file:\n\n"
                "**For IBM Cloud (SaaS — most users):**\n"
                "  IBM_URL=https://us-south.ml.cloud.ibm.com\n"
                "  *(also available: eu-de, eu-gb, jp-tok, au-syd)*\n\n"
                "**For Cloud Pak for Data (on-premise):**\n"
                "  IBM_URL=https://<your-cpd-host>\n"
                "  *(the app will automatically add instance_id=\"openshift\")*\n\n"
                "Restart the app after updating `.env`."
            )
        elif "API key" in error_msg or "401" in error_msg or "Unauthorized" in error_msg:
            return (
                "⚠️ **Authentication failed.** Please check your IBM_API_KEY in `.env`.\n"
                "Generate a new key at: https://cloud.ibm.com/iam/apikeys"
            )
        elif "project" in error_msg.lower() or "404" in error_msg:
            return (
                "⚠️ **Project not found.** Please verify IBM_PROJECT_ID in `.env`.\n"
                "Find it in your Watsonx.ai project → Manage → General tab."
            )
        elif "model" in error_msg.lower() and ("not supported" in error_msg.lower() or "not found" in error_msg.lower() or "400" in error_msg):
            return (
                f"⚠️ **Model not supported:** `{WATSONX_MODEL}`.\n\n"
                "Set WATSONX_MODEL in your `.env` to one of these supported models:\n"
                "  • meta-llama/llama-3-3-70b-instruct          (best quality — default)\n"
                "  • meta-llama/llama-4-maverick-17b-128e-instruct-fp8  (faster)\n"
                "  • mistralai/mistral-small-3-1-24b-instruct-2503      (lightweight)\n\n"
                "Then restart the app."
            )
        else:
            return (
                f"⚠️ Watsonx.ai error: {error_msg[:300]}\n\n"
                "Check your `.env` values:\n"
                "  IBM_API_KEY, IBM_PROJECT_ID, IBM_URL, WATSONX_MODEL"
            )

# ── Helper: BMI Calculator ────────────────────────────────────────────────────
def calculate_bmi(weight_kg: float, height_cm: float) -> dict:
    """Calculate BMI and return category with advice."""
    height_m = height_cm / 100
    bmi = round(weight_kg / (height_m ** 2), 1)
    
    if bmi < 18.5:
        category = "Underweight"
        color = "warning"
        advice = "Consider a calorie-surplus diet rich in proteins and healthy fats."
    elif 18.5 <= bmi < 25:
        category = "Normal Weight"
        color = "success"
        advice = "Great! Maintain your current balanced diet and active lifestyle."
    elif 25 <= bmi < 30:
        category = "Overweight"
        color = "warning"
        advice = "A moderate calorie-deficit diet with regular exercise is recommended."
    else:
        category = "Obese"
        color = "danger"
        advice = "Please consult a healthcare provider. Focus on whole foods and gradual weight loss."

    # Calculate ideal weight range (BMI 18.5–24.9)
    ideal_min = round(18.5 * (height_m ** 2), 1)
    ideal_max = round(24.9 * (height_m ** 2), 1)

    return {
        "bmi": bmi,
        "category": category,
        "color": color,
        "advice": advice,
        "ideal_min": ideal_min,
        "ideal_max": ideal_max
    }

# ── Helper: TDEE / Calorie Calculator ────────────────────────────────────────
def calculate_calories(age: int, gender: str, weight_kg: float, 
                        height_cm: float, activity: str, goal: str) -> dict:
    """Mifflin-St Jeor BMR → TDEE → goal-adjusted calories."""
    if gender.lower() == "male":
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
    else:
        bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age - 161

    activity_multipliers = {
        "sedentary": 1.2,
        "light": 1.375,
        "moderate": 1.55,
        "active": 1.725,
        "very_active": 1.9
    }
    tdee = bmr * activity_multipliers.get(activity, 1.55)

    goal_adjustments = {
        "weight_loss": -500,
        "mild_loss": -250,
        "maintain": 0,
        "mild_gain": 250,
        "muscle_gain": 500
    }
    target = tdee + goal_adjustments.get(goal, 0)

    return {
        "bmr": round(bmr),
        "tdee": round(tdee),
        "target_calories": round(target),
        "protein_g": round(weight_kg * 1.6),
        "carbs_g": round((target * 0.45) / 4),
        "fat_g": round((target * 0.25) / 9)
    }

# ── Flask Routes ──────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Serve the main application page."""
    return render_template("index.html")

@app.route("/api/chat", methods=["POST"])
def chat():
    """Handle chat messages and return AI response."""
    data = request.get_json()
    user_message = data.get("message", "").strip()
    user_profile = data.get("profile", {})

    if not user_message:
        return jsonify({"error": "Message cannot be empty"}), 400

    # Maintain conversation history in session
    if "conversation" not in session:
        session["conversation"] = []

    session["conversation"].append({
        "role": "user",
        "content": user_message,
        "timestamp": datetime.now().isoformat()
    })

    ai_response = generate_response(
        user_message,
        session["conversation"][:-1],  # history without current message
        user_profile
    )

    session["conversation"].append({
        "role": "assistant",
        "content": ai_response,
        "timestamp": datetime.now().isoformat()
    })
    session.modified = True

    return jsonify({
        "response": ai_response,
        "timestamp": datetime.now().strftime("%H:%M")
    })

@app.route("/api/bmi", methods=["POST"])
def bmi_endpoint():
    """Calculate BMI from weight and height."""
    data = request.get_json()
    try:
        weight = float(data["weight"])
        height = float(data["height"])
        result = calculate_bmi(weight, height)
        return jsonify(result)
    except (KeyError, ValueError, ZeroDivisionError) as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/calories", methods=["POST"])
def calories_endpoint():
    """Calculate daily calorie needs."""
    data = request.get_json()
    try:
        result = calculate_calories(
            age=int(data["age"]),
            gender=data["gender"],
            weight_kg=float(data["weight"]),
            height_cm=float(data["height"]),
            activity=data.get("activity", "moderate"),
            goal=data.get("goal", "maintain")
        )
        return jsonify(result)
    except (KeyError, ValueError) as e:
        return jsonify({"error": str(e)}), 400

@app.route("/api/meal-plan", methods=["POST"])
def meal_plan_endpoint():
    """Generate a quick meal plan via the AI agent."""
    data = request.get_json()
    profile = data.get("profile", {})
    days = data.get("days", 3)
    cuisine = data.get("cuisine", "Indian")

    prompt = (
        f"Create a {days}-day {cuisine} meal plan for a "
        f"{profile.get('age', 'adult')} year old {profile.get('gender', 'person')} "
        f"with goal: {profile.get('goal', 'general wellness')}. "
        f"Dietary preference: {profile.get('diet', 'No restriction')}. "
        f"Include Breakfast, Lunch, Dinner, and 2 snacks each day. "
        f"Add calories and macro summary per day."
    )

    response = generate_response(prompt, [], profile)
    return jsonify({"meal_plan": response})

@app.route("/api/family-plan", methods=["POST"])
def family_plan_endpoint():
    """Generate nutrition recommendations for a family."""
    data = request.get_json()
    members = data.get("members", [])
    
    if not members:
        return jsonify({"error": "No family members provided"}), 400

    members_text = "\n".join(
        f"- {m.get('name')}, Age {m.get('age')}, {m.get('gender')}, "
        f"Goal: {m.get('goal', 'general health')}, Conditions: {m.get('conditions', 'None')}"
        for m in members
    )
    
    prompt = (
        f"Create personalized nutrition recommendations for this family:\n{members_text}\n\n"
        f"For each member, provide:\n"
        f"1. Daily calorie target\n"
        f"2. Key nutrients to focus on\n"
        f"3. Recommended Indian foods\n"
        f"4. Foods to limit\n"
        f"5. One practical meal tip"
    )

    response = generate_response(prompt, [])
    return jsonify({"family_plan": response})

@app.route("/api/clear-chat", methods=["POST"])
def clear_chat():
    """Clear conversation history."""
    session.pop("conversation", None)
    return jsonify({"status": "cleared"})

@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "model": WATSONX_MODEL,
        "timestamp": datetime.now().isoformat(),
        "api_configured": bool(IBM_API_KEY and IBM_PROJECT_ID)
    })

# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    print(f"""
╔══════════════════════════════════════════════════════╗
║   🥗 NutriSage AI Nutrition Agent                   ║
║   Model  : {WATSONX_MODEL:<40}║
║   URL    : http://localhost:{port}                      ║
║   API Key: {'✅ Configured' if IBM_API_KEY else '❌ Missing — set IBM_API_KEY in .env':<40}║
╚══════════════════════════════════════════════════════╝
""")
    app.run(host="0.0.0.0", port=port, debug=debug)
