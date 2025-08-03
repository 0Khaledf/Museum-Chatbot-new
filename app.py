from flask import Flask, render_template, request, jsonify, send_from_directory, session
import os
import random
import threading
import io
import base64
import pandas as pd
import numpy as np
from sentence_transformers import SentenceTransformer
from config import Config
from datetime import datetime
from gtts import gTTS
import speech_recognition as sr
from pydub import AudioSegment
from pydub.playback import play
from flask_cors import CORS

app = Flask(__name__, static_folder='static', template_folder='templates')
CORS(app)
app.config.from_object(Config)
app.secret_key = 'your-very-secret-key-here'  # Change this to a strong secret key

# Initialize datasets and models
datasets = {}
embeddings = {}
models = {}

# Audio configuration
AUDIO_CACHE_DIR = "audio_cache"
os.makedirs(AUDIO_CACHE_DIR, exist_ok=True)

def load_datasets():
    print("Loading datasets...")
    try:
        # English dataset
        df_en = pd.read_excel(Config.EXCEL_PATH_EN)
        df_en['combined_info'] = (
            df_en['Name'].astype(str) + ". " + 
            df_en['info'].astype(str) + ". " + 
            df_en['material'].astype(str) + ". " + 
            df_en['Gallery num'].astype(str))
        df_en['image_url'] = '/pic/' + df_en['Path (pic)'].str.extract(r'(\d+\.jpg)')[0]
        datasets['en'] = df_en
        
        # Arabic dataset
        df_ar = pd.read_excel(Config.EXCEL_PATH_AR)
        df_ar['combined_info'] = (
            df_ar['اسم'].astype(str) + ". " + 
            df_ar['معلومات رقم'].astype(str) + ". " + 
            df_ar['مادة رقم'].astype(str) + ". " + 
            df_ar['رقم المعرض رقم'].astype(str))
        df_ar['image_url'] = '/pic/' + df_ar['Path (pic)'].str.extract(r'(\d+\.jpg)')[0]
        datasets['ar'] = df_ar
        
        print("Datasets loaded successfully!")
    except Exception as e:
        print(f"Error loading datasets: {str(e)}")
        raise

def initialize_models():
    print("Initializing language models...")
    try:
        models['en'] = SentenceTransformer('all-MiniLM-L6-v2')
        models['ar'] = SentenceTransformer('distiluse-base-multilingual-cased')
        
        for lang in ['en', 'ar']:
            embeddings[lang] = models[lang].encode(datasets[lang]['combined_info'].tolist())
        print("Models initialized successfully!")
    except Exception as e:
        print(f"Error initializing models: {str(e)}")
        raise

# Load data and models at startup
try:
    load_datasets()
    initialize_models()
except Exception as e:
    print(f"Failed to initialize: {str(e)}")
    exit(1)

# Enhanced Response Templates
RESPONSE_TEMPLATES = {
    'en': {
        'greetings': [
            "Hello and welcome to the Egyptian Museum! I'm your AI guide. What would you like to explore today?",
            "Greetings! You're speaking with the Egyptian Museum's virtual assistant. How may I assist you?",
            "Welcome to the Egyptian Museum! I'm here to help you discover our amazing artifacts. What interests you?"
        ],
        'farewells': [
            "Thank you for visiting the Egyptian Museum virtually! Come see us in person soon!",
            "It was wonderful sharing our collection with you. Have a great day!",
            "Goodbye! Remember, our doors are always open for your next adventure in history."
        ],
        'thanks': [
            "You're most welcome! Ancient Egypt has so many stories to tell - what else intrigues you?",
            "My pleasure! Did you know our museum houses over 120,000 artifacts spanning 5,000 years?",
            "Happy to help! Would you like to hear an interesting fact about another artifact?"
        ],
        'positive_feedback': [
            "Wonderful! I'm always excited when visitors show such interest in our collection.",
            "Fascinating choice! That's one of my personal favorites too.",
            "Excellent! That artifact has quite an interesting history behind it."
        ],
        'clarifications': [
            "I want to make sure I understand - could you tell me more about what you're looking for?",
            "There are so many amazing artifacts here - could you be more specific?",
            "I'd love to help! Could you rephrase your question so I can find the perfect artifacts for you?"
        ],
        'no_matches': [
            "Hmm, I'm not finding exact matches. Here are some similar artifacts you might enjoy:",
            "That's an interesting request! While I don't have exact matches, these might interest you:",
            "Let me suggest some related artifacts from our collection:"
        ],
        'suggestions': [
            "Popular artifacts: Tutankhamun's mask, Narmer Palette, Ramses II statue",
            "Current exhibitions: Mummies of the Pharaohs, Daily Life in Ancient Egypt",
            "Museum services: Guided tours, Audio guides, Children's activities"
        ],
        'museum_info': {
            'hours': "We're open daily from 9AM to 5PM, except Tuesdays when we're closed.",
            'location': "You'll find us at 100 Museum Street in downtown Cairo, near Tahrir Square.",
            'tickets': "Admission is $15 for adults, $10 for students with ID, and free for children under 12."
        },
        'artifact_intros': [
            "Let me tell you about {}...",
            "Ah, {} is one of our most fascinating pieces!",
            "You've selected {} - an excellent choice!"
        ],
        'follow_ups': [
            "Would you like to know more about this artifact?",
            "Should I find similar artifacts for you?",
            "Would you like to hear about its discovery and significance?"
        ],
        'artifact_found': "Here's what I found:",
        'listening': "I'm listening carefully...",
        'no_speech': "I didn't hear anything. Please try again.",
        'mic_error': "I can't access the microphone. Please check your permissions."
    },
    'ar': {
        'greetings': [
            "مرحبًا بكم في المتحف المصري! أنا مرشدكم الافتراضي. ما الذي ترغب في استكشافه اليوم؟",
            "أهلاً وسهلاً! أنا المساعد الافتراضي للمتحف المصري. كيف يمكنني مساعدتك؟",
            "مرحبًا! أنا هنا لمساعدتك في اكتشاف كنوزنا الأثرية. ما الذي يثير اهتمامك؟"
        ],
        'farewells': [
            "شكرًا لزيارتكم الافتراضية للمتحف المصري! نتمنى زيارتكم قريبًا!",
            "كان من دواعي سروري مشاركة مجموعتنا معكم. أتمنى لكم يومًا رائعًا!",
            "إلى اللقاء! تذكروا أن أبوابنا مفتوحة دائمًا لمغامراتكم التاريخية القادمة."
        ],
        'thanks': [
            "العفو! مصر القديمة تحوي العديد من القصص - ما الذي يثير فضولك أيضًا؟",
            "إنه شرف لي! هل تعلم أن متحفنا يحتوي على أكثر من 120 ألف قطعة أثرية تمتد على 5000 عام؟",
            "سعيد بمساعدتك! هل ترغب في سماع معلومة مثيرة عن قطعة أخرى؟"
        ],
        'positive_feedback': [
            "رائع! دائمًا ما أتحمس عندما يظهر الزوار اهتمامًا بمجموعتنا.",
            "اختيار ممتاز! هذه أيضًا إحدى قطعي المفضلة.",
            "ممتاز! هذه القطعة لها تاريخ مثير للاهتمام."
        ],
        'clarifications': [
            "أريد أن أتأكد من فهمي - هل يمكنك إخباري بالمزيد عما تبحث عنه؟",
            "هناك العديد من القطع الأثرية الرائعة هنا - هل يمكنك أن تكون أكثر تحديدًا؟",
            "أحب مساعدتك! هل يمكنك إعادة صياغة سؤالك حتى أتمكن من العثور على القطع المثالية لك؟"
        ],
        'no_matches': [
            "همم، لا أجد تطابقًا تامًا. إليك بعض القطع المشابهة التي قد تعجبك:",
            "طلب مثير للاهتمام! بينما لا أملك تطابقًا تامًا، هذه القطع قد تهمك:",
            "دعني أقترح بعض القطع ذات الصلة من مجموعتنا:"
        ],
        'suggestions': [
            "قطع شهيرة: قناع توت عنخ آمون، لوحة نارمر، تمثال رمسيس الثاني",
            "المعارض الحالية: مومياوات الفراعنة، الحياة اليومية في مصر القديمة",
            "خدمات المتحف: جولات إرشادية، أدلة صوتية، أنشطة للأطفال"
        ],
        'museum_info': {
            'hours': "نحن نفتح أبوابنا يوميًا من 9 صباحًا إلى 5 مساءً، ما عدا أيام الثلاثاء.",
            'location': "ستجدنا في 100 شارع المتحف في وسط القاهرة، بالقرب من ميدان التحرير.",
            'tickets': "تذكرة الدخول 15 دولارًا للكبار، 10 دولارات للطلاب ببطاقة هوية، ومجانية للأطفال تحت 12 سنة."
        },
        'artifact_intros': [
            "دعني أخبرك عن {}...",
            "آه، {} هي إحدى أكثر قطعنا إثارة للاهتمام!",
            "لقد اخترت {} - اختيار ممتاز!"
        ],
        'follow_ups': [
            "هل ترغب في معرفة المزيد عن هذه القطعة؟",
            "هل أبحث لك عن قطع مشابهة؟",
            "هل ترغب في سماع قصة اكتشافها وأهميتها؟"
        ],
        'artifact_found': "إليك ما وجدته:",
        'listening': "أنا أستمع بعناية...",
        'no_speech': "لم أسمع أي شيء. يرجى المحاولة مرة أخرى.",
        'mic_error': "لا يمكنني الوصول إلى الميكروفون. يرجى التحقق من الأذونات."
    }
}

def generate_fun_fact(artifact, lang):
    """Generate an interesting fact about the artifact"""
    materials = {
        'gold': 'gold was considered the flesh of the gods',
        'granite': 'granite was quarried in Aswan and transported down the Nile',
        'limestone': 'limestone was the most common building material in ancient Egypt',
        'wood': 'wood was scarce in ancient Egypt and highly valued',
        'bronze': 'bronze was used for tools, weapons, and sacred objects',
        'الذهب': 'كان الذهب يعتبر لحم الآلهة',
        'الجرانيت': 'تم استخراج الجرانيت من أسوان ونقله عبر النيل',
        'الحجر الجيري': 'كان الحجر الجيري أكثر مواد البناء شيوعًا في مصر القديمة',
        'الخشب': 'كان الخشب نادرًا في مصر القديمة وكان ذا قيمة عالية',
        'البرونز': 'استخدم البرونز في الأدوات والأسلحة والأشياء المقدسة'
    }
    
    material = str(artifact['material'] if lang == 'en' else artifact['مادة رقم']).lower()
    for mat, fact in materials.items():
        if mat in material:
            if lang == 'en':
                return f"Fun fact: This artifact is made of {mat.split()[0]}, which {fact}."
            else:
                return f"معلومة ممتعة: هذه القطعة مصنوعة من {mat.split()[0]}، الذي {fact}."
    
    # Default fun fact
    if lang == 'en':
        return "Interesting artifact from ancient Egypt's rich history."
    else:
        return "قطعة أثرية مثيرة من تاريخ مصر القديمة الغني."

def handle_conversation(query, lang):
    """Handle general conversation not related to specific artifacts"""
    query = query.lower()
    
    # Time/Date
    if any(word in query for word in ['time', 'الساعة']):
        now = datetime.now()
        if lang == 'en':
            return f"The current time is {now.strftime('%I:%M %p')}."
        else:
            return f"الساعة الآن هي {now.strftime('%I:%M %p')}."
    
    if any(word in query for word in ['date', 'today', 'التاريخ', 'اليوم']):
        now = datetime.now()
        if lang == 'en':
            return f"Today is {now.strftime('%A, %B %d, %Y')}."
        else:
            return f"اليوم هو {now.strftime('%A، %d %B، %Y')}."
    
    # Greetings
    if any(word in query for word in ['hello', 'hi', 'hey', 'مرحبا', 'اهلا', 'السلام']):
        return {
            'response': random.choice(RESPONSE_TEMPLATES[lang]['greetings']),
            'suggestions': RESPONSE_TEMPLATES[lang]['suggestions']
        }
    
    # Farewells
    if any(word in query for word in ['bye', 'goodbye', 'see you', 'مع السلامة', 'وداعا', 'الى اللقاء']):
        return {
            'response': random.choice(RESPONSE_TEMPLATES[lang]['farewells']),
            'end_conversation': True
        }
    
    # Thanks
    if any(word in query for word in ['thank', 'thanks', 'شكرا', 'متشكر']):
        return {
            'response': random.choice(RESPONSE_TEMPLATES[lang]['thanks']),
            'suggestions': RESPONSE_TEMPLATES[lang]['suggestions']
        }
    
    # Museum facts
    if any(word in query for word in ['tell me about', 'about the museum', 'عن المتحف', 'معلومات']):
        return {
            'response': random.choice([
                RESPONSE_TEMPLATES[lang]['museum_info']['hours'],
                RESPONSE_TEMPLATES[lang]['museum_info']['location'],
                RESPONSE_TEMPLATES[lang]['museum_info']['tickets']
            ]),
            'suggestions': RESPONSE_TEMPLATES[lang]['suggestions']
        }
    
    # Positive feedback
    if any(word in query for word in ['great', 'awesome', 'cool', 'رائع', 'ممتاز', 'جميل']):
        return {
            'response': random.choice(RESPONSE_TEMPLATES[lang]['positive_feedback']),
            'suggestions': RESPONSE_TEMPLATES[lang]['suggestions']
        }
    
    return None

@app.route('/')
def home():
    session.clear()
    return render_template('index.html')

@app.route('/voice_interface')
def voice_interface():
    return render_template('voice_interface.html')

@app.route('/pic/<filename>')
def serve_image(filename):
    return send_from_directory(app.config['IMAGE_DIR'], filename)

@app.route('/chat', methods=['POST'])
def chat():
    lang = request.json.get('language', 'en')
    session['language'] = lang
    
    user_query = request.json.get('query', '').strip().lower()
    voice_response = request.json.get('voice_response', False)
    
    # First try conversational responses
    conv_response = handle_conversation(user_query, lang)
    if conv_response:
        if voice_response:
            threading.Thread(target=play_voice_response, args=(conv_response['response'], lang)).start()
        return jsonify(conv_response)
    
    # Then try museum info
    if any(word in user_query for word in ['hours', 'time', 'open', 'ساعات', 'وقت', 'يفتح']):
        response_text = RESPONSE_TEMPLATES[lang]['museum_info']['hours']
    elif any(word in user_query for word in ['location', 'address', 'where', 'عنوان', 'مكان', 'اين']):
        response_text = RESPONSE_TEMPLATES[lang]['museum_info']['location']
    elif any(word in user_query for word in ['ticket', 'price', 'cost', 'how much', 'تذكرة', 'سعر', 'تكلفة']):
        response_text = RESPONSE_TEMPLATES[lang]['museum_info']['tickets']
    else:
        # Handle artifact search
        try:
            query_embedding = models[lang].encode([user_query])[0]
            similarities = np.dot(embeddings[lang], query_embedding)
            top_indices = np.argsort(similarities)[::-1][:3]
            top_artifacts = []
            
            for idx in top_indices:
                artifact = datasets[lang].iloc[idx]
                artifact_data = {
                    'name': artifact['Name'] if lang == 'en' else artifact['اسم'],
                    'description': artifact['info'] if lang == 'en' else artifact['معلومات رقم'],
                    'material': artifact['material'] if lang == 'en' else artifact['مادة رقم'],
                    'location': artifact['Gallery num'] if lang == 'en' else artifact['رقم المعرض رقم'],
                    'image_url': artifact['image_url'],
                    'fun_fact': generate_fun_fact(artifact, lang)
                }
                top_artifacts.append(artifact_data)
            
            if len(top_artifacts) > 0:
                intro = random.choice(RESPONSE_TEMPLATES[lang]['artifact_intros']).format(top_artifacts[0]['name'])
                response_text = f"{intro} {RESPONSE_TEMPLATES[lang]['artifact_found']}"
            else:
                response_text = random.choice(RESPONSE_TEMPLATES[lang]['no_matches'])
            
            if voice_response:
                threading.Thread(target=play_voice_response, args=(response_text, lang)).start()
                
            return jsonify({
                'response': response_text,
                'artifacts': top_artifacts,
                'follow_up': random.choice(RESPONSE_TEMPLATES[lang]['follow_ups'])
            })
            
        except Exception as e:
            print(f"Error processing query: {e}")
            response_text = random.choice(RESPONSE_TEMPLATES[lang]['clarifications'])
    
    if voice_response:
        threading.Thread(target=play_voice_response, args=(response_text, lang)).start()
        
    return jsonify({
        'response': response_text,
        'suggestions': RESPONSE_TEMPLATES[lang]['suggestions']
    })

def play_voice_response(text, lang):
    try:
        tts = gTTS(text=text, lang='en' if lang == 'en' else 'ar')
        mp3_fp = io.BytesIO()
        tts.write_to_fp(mp3_fp)
        mp3_fp.seek(0)
        audio = AudioSegment.from_file(mp3_fp, format="mp3")
        play(audio)
    except Exception as e:
        print(f"Error playing voice response: {e}")

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)