import json
import os
import re
import requests
from datetime import datetime
from django.conf import settings
from django.http import JsonResponse, HttpResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.core.exceptions import ImproperlyConfigured
import google.generativeai as genai

# ---------------- Environment & Gemini API ----------------
OPENWEATHER_API_KEY = settings.OPENWEATHER_API_KEY
GEMINI_API_KEY = settings.GEMINI_API_KEY

if not GEMINI_API_KEY:
    raise ImproperlyConfigured("GEMINI_API_KEY not set.")

genai.configure(api_key=GEMINI_API_KEY)

# ---------------- Helper Functions ----------------
def normalize(text: str) -> str:
    text = text.lower()
    replacements = {
        r'\bu\b': 'you', r'\br\b': 'are',
        r'\bpls\b|\bplz\b': 'please', r'\bthx\b|\btnx\b': 'thanks',
        r'\bok\b|\bokay\b|\btheek hai\b|\bthik hai\b': 'ok',
        r'\bhi\b|\bhello\b|\bnamaste\b': 'hello', r'\bbye\b|\balvida\b': 'bye',
        r'\bmausam\b|\bweather\b': 'weather', r'\bhawa\b|\bair\b': 'air',
        r'\bpani\b|\bwater\b': 'water', r'\bpollution\b|\bpradushan\b': 'pollution',
        r'\bprecaution\b|\bsafety\b': 'precaution', r'\bkaaran\b|\bcause\b': 'cause',
        r'\bhelp\b|\bmadad\b': 'help', r'\bthank you\b|\bthanks\b|\bdhanyavad\b': 'thank you',
    }
    for pat, rep in replacements.items():
        text = re.sub(pat, rep, text)
    return re.sub(r'\s+', ' ', text).strip()


def detect_hindi(text: str) -> bool:
    return bool(re.search('[\u0900-\u097F]', text))


def get_weather(lat: float, lon: float) -> dict:
    """Fetch weather info from OpenWeather API"""
    try:
        url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&units=metric&appid={OPENWEATHER_API_KEY}"
        resp = requests.get(url)
        resp.raise_for_status()
        data = resp.json()
        city = data.get('name', 'Unknown')
        desc = data['weather'][0]['description']
        temp = data['main']['temp']
        return {
            'hi': f"🌤 {city} का वर्तमान मौसम: {desc}, तापमान: {temp}°C।",
            'en': f"🌤 Current weather in {city}: {desc}, Temp: {temp}°C."
        }
    except Exception as e:
        print(f"Weather API error: {e}")
        return {'hi': "⚠️ मौसम की जानकारी नहीं मिल पाई।", 'en': "⚠️ Could not fetch weather."}


# ---------------- Chat View ----------------
@csrf_exempt
def chat_view(request):
    if request.method == 'GET':
        template_path = os.path.join(settings.BASE_DIR, 'chatbot', 'templates', 'chatbot', 'chat.html')
        if os.path.exists(template_path):
            with open(template_path, 'r', encoding='utf-8') as f:
                return HttpResponse(f.read())
        return JsonResponse({'message': 'AeroCastBot Chat endpoint. Use POST to send messages.'})

    if request.method != 'POST':
        return JsonResponse({'error': f'Method {request.method} not allowed.'}, status=405)

    try:
        data = json.loads(request.body)
        message = data.get('message', '').strip()
        coords = data.get('coords')
    except json.JSONDecodeError:
        return JsonResponse({'reply_hi': '⚠️ अमान्य JSON।', 'reply_en': '⚠️ Invalid JSON format.'}, status=400)

    if not message:
        return JsonResponse({'reply_hi': '⚠️ कृपया संदेश भेजें।', 'reply_en': '⚠️ Please send a valid message.'}, status=400)

    input_text = normalize(message)

    # ---------------- Basic Replies ----------------
    basic_map = {
        'hello': ("नमस्ते! मैं AeroCastBot हूँ — वायु गुणवत्ता सहायक।", "Hello! I’m AeroCastBot — your air quality assistant."),
        'thank you': ("आपका स्वागत है! सुरक्षित रहें और स्वच्छ हवा में साँस लें।", "You're welcome! Stay safe and breathe clean."),
        'ok': ("ठीक है।", "Okay."),
        'bye': ("अलविदा! स्वस्थ रहें।", "Goodbye! Stay safe."),
    }
    for key, (hi_msg, en_msg) in basic_map.items():
        if key in input_text:
            return JsonResponse({'reply_hi': hi_msg, 'reply_en': en_msg})

    # ---------------- Weather Handling ----------------
    if "weather" in input_text:
        if coords and coords.get('lat') and coords.get('lon'):
            weather = get_weather(coords['lat'], coords['lon'])
            return JsonResponse({'reply_hi': weather['hi'], 'reply_en': weather['en']})
        return JsonResponse({
            'reply_hi': "🌤 कृपया मौसम की जानकारी के लिए स्थान अनुमति दें।",
            'reply_en': "🌤 Please allow location access for weather updates."
        })

    # ---------------- Gemini AI ----------------
    system_prompt = f"""
You are AeroCastBot — an AI expert explaining air pollution (NO₂, O₃, PM2.5) and water pollution (pH, BOD, COD, metals).
Respond in English then after in Hindi concisely. If user mentions their location, give local pollution precautions.
Current Date: {timezone.now().strftime('%A, %B %d, %Y')}
User location: {coords if coords else 'unknown'}
"""

    try:
        # ✅ Use a working Gemini model
        model = genai.GenerativeModel("models/gemini-2.5-flash")
        response = model.generate_content([system_prompt, message])

        reply_text = response.text or "⚠️ Could not generate response."
        return JsonResponse({'reply_hi': reply_text, 'reply_en': reply_text})

    except Exception as e:
        print(f"Gemini API error: {e}")
        return JsonResponse({
            'reply_hi': "⚠️ AI से उत्तर नहीं मिला।",
            'reply_en': "⚠️ Could not generate response."
        }, status=500)
