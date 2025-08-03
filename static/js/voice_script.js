document.addEventListener('DOMContentLoaded', function() {
    const chatBox = document.getElementById('chatBox');
    const listenEnBtn = document.getElementById('listenEn');
    const listenArBtn = document.getElementById('listenAr');
    const stopBtn = document.getElementById('stop');
    const textInput = document.getElementById('textInput');
    const textSubmit = document.getElementById('textSubmit');
    const toggleLanguageBtn = document.getElementById('toggleLanguage');
    
    let currentLanguage = 'en';
    let isListening = false;
    let recognition = null;
    
    // Language-specific responses
    const CONVERSATIONAL_RESPONSES = {
        'en': {
            'greetings': ["Hello! Welcome to the Egyptian Museum AI Guide. How can I assist you today?"],
            'listening': "Listening for English...",
            'stop': "Stopped listening",
            'error': "Sorry, I didn't catch that. Please try again.",
            'mic_error': "Microphone access denied. Please enable microphone permissions.",
            'no_speech': "No speech detected. Please try again."
        },
        'ar': {
            'greetings': ["مرحبًا! أهلاً بك في الدليل الذكي للمتحف المصري. كيف يمكنني مساعدتك اليوم؟"],
            'listening': "جاري الاستماع للغة العربية...",
            'stop': "توقف عن الاستماع",
            'error': "عذرًا، لم أفهم ذلك. يرجى المحاولة مرة أخرى.",
            'mic_error': "تم رفض الوصول إلى الميكروفون. يرجى تمكين أذونات الميكروفون.",
            'no_speech': "لم يتم اكتشاف أي كلام. يرجى المحاولة مرة أخرى."
        }
    };
    
    // Initialize the interface
    function initInterface() {
        updateLanguageUI();
        addSystemMessage(CONVERSATIONAL_RESPONSES[currentLanguage]['greetings'][0]);
    }
    
    // Add message to chat box
    function addMessage(text, sender, isArtifact = false) {
        const div = document.createElement('div');
        div.className = `${sender}-message`;
        
        if (isArtifact) {
            div.innerHTML = `
                <div class="artifact-card">
                    <h3>${text.name}</h3>
                    <p>${text.description}</p>
                    <div class="artifact-details">
                        <p><strong>${currentLanguage === 'en' ? 'Material:' : 'المادة:'}</strong> ${text.material}</p>
                        <p><strong>${currentLanguage === 'en' ? 'Location:' : 'الموقع:'}</strong> ${text.location}</p>
                    </div>
                    ${text.image_url ? `<img src="${text.image_url}" class="artifact-image" onerror="this.style.display='none'">` : ''}
                </div>
            `;
        } else {
            div.textContent = text;
        }
        
        chatBox.appendChild(div);
        chatBox.scrollTop = chatBox.scrollHeight;
    }
    
    // Add system message
    function addSystemMessage(text) {
        const div = document.createElement('div');
        div.className = 'system-message';
        div.textContent = text;
        chatBox.appendChild(div);
        chatBox.scrollTop = chatBox.scrollHeight;
    }
    
    // Add error message
    function addErrorMessage(text) {
        const div = document.createElement('div');
        div.className = 'error-message';
        div.textContent = text;
        chatBox.appendChild(div);
        chatBox.scrollTop = chatBox.scrollHeight;
    }
    
    // Show listening indicator
    function showListeningIndicator() {
        const div = document.createElement('div');
        div.className = 'listening-indicator';
        div.textContent = CONVERSATIONAL_RESPONSES[currentLanguage]['listening'];
        div.id = 'listening-indicator';
        chatBox.appendChild(div);
        chatBox.scrollTop = chatBox.scrollHeight;
    }
    
    // Hide listening indicator
    function hideListeningIndicator() {
        const indicator = document.getElementById('listening-indicator');
        if (indicator) {
            indicator.remove();
        }
    }
    
    // Update UI based on current language
    function updateLanguageUI() {
        if (currentLanguage === 'en') {
            document.body.setAttribute('dir', 'ltr');
            toggleLanguageBtn.textContent = 'Switch to العربية';
            listenEnBtn.querySelector('.text').textContent = 'Speak English';
            listenArBtn.querySelector('.text').textContent = 'تحدث بالعربية';
            stopBtn.querySelector('.text').textContent = 'Stop';
            textInput.placeholder = 'Type your question here...';
            textSubmit.textContent = 'Send';
        } else {
            document.body.setAttribute('dir', 'rtl');
            toggleLanguageBtn.textContent = 'التبديل إلى English';
            listenEnBtn.querySelector('.text').textContent = 'Speak English';
            listenArBtn.querySelector('.text').textContent = 'تحدث بالعربية';
            stopBtn.querySelector('.text').textContent = 'توقف';
            textInput.placeholder = 'اكتب سؤالك هنا...';
            textSubmit.textContent = 'إرسال';
        }
    }
    
    // Show suggestions
    function showSuggestions(suggestions) {
        const suggestionsDiv = document.createElement('div');
        suggestionsDiv.className = 'suggestions';
        
        suggestions.forEach(suggestion => {
            const btn = document.createElement('button');
            btn.className = 'suggestion-btn';
            btn.textContent = suggestion;
            btn.addEventListener('click', () => {
                addMessage(suggestion, 'user');
                processUserInput(suggestion, currentLanguage);
            });
            suggestionsDiv.appendChild(btn);
        });
        
        chatBox.appendChild(suggestionsDiv);
        chatBox.scrollTop = chatBox.scrollHeight;
    }
    
    // Toggle between English and Arabic
    toggleLanguageBtn.addEventListener('click', function() {
        currentLanguage = currentLanguage === 'en' ? 'ar' : 'en';
        updateLanguageUI();
        addSystemMessage(CONVERSATIONAL_RESPONSES[currentLanguage]['greetings'][0]);
    });
    
    // Start listening for English
    listenEnBtn.addEventListener('click', function() {
        if (isListening) return;
        startListening('en');
    });
    
    // Start listening for Arabic
    listenArBtn.addEventListener('click', function() {
        if (isListening) return;
        startListening('ar');
    });
    
    // Stop listening
    stopBtn.addEventListener('click', function() {
        if (isListening && recognition) {
            recognition.stop();
            addSystemMessage(CONVERSATIONAL_RESPONSES[currentLanguage]['stop']);
            isListening = false;
        }
    });
    
    // Send text message
    textSubmit.addEventListener('click', sendTextMessage);
    textInput.addEventListener('keypress', function(e) {
        if (e.key === 'Enter') sendTextMessage();
    });
    
    // Initialize speech recognition
    function initSpeechRecognition() {
        try {
            recognition = new (window.SpeechRecognition || window.webkitSpeechRecognition)();
            recognition.continuous = false;
            recognition.interimResults = false;
            
            recognition.onstart = function() {
                isListening = true;
                showListeningIndicator();
            };
            
            recognition.onend = function() {
                isListening = false;
                hideListeningIndicator();
            };
            
            recognition.onerror = function(event) {
                isListening = false;
                hideListeningIndicator();
                
                if (event.error === 'not-allowed') {
                    addErrorMessage(CONVERSATIONAL_RESPONSES[currentLanguage]['mic_error']);
                } else if (event.error === 'no-speech') {
                    addErrorMessage(CONVERSATIONAL_RESPONSES[currentLanguage]['no_speech']);
                } else {
                    addErrorMessage(CONVERSATIONAL_RESPONSES[currentLanguage]['error']);
                }
            };
            
            return true;
        } catch (e) {
            console.error('Speech recognition not supported', e);
            addErrorMessage(currentLanguage === 'en' 
                ? "Speech recognition is not supported in your browser" 
                : "الاستماع للصوت غير مدعوم في متصفحك");
            return false;
        }
    }
    
    // Start listening with specified language
    function startListening(lang) {
        if (!recognition && !initSpeechRecognition()) {
            return;
        }
        
        recognition.lang = lang === 'en' ? 'en-US' : 'ar-EG';
        recognition.start();
        
        recognition.onresult = function(event) {
            const transcript = event.results[0][0].transcript;
            addMessage(transcript, 'user');
            processUserInput(transcript, lang);
        };
    }
    
    // Process user input (voice or text)
    function processUserInput(input, lang) {
        fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ 
                query: input,
                language: lang,
                voice_response: true
            })
        })
        .then(response => {
            if (!response.ok) {
                throw new Error('Network response was not ok');
            }
            return response.json();
        })
        .then(data => {
            if (data.response) {
                addMessage(data.response, 'bot');
                
                if (data.artifacts && data.artifacts.length > 0) {
                    data.artifacts.forEach(artifact => {
                        addMessage(artifact, 'bot', true);
                    });
                }
                
                if (data.suggestions) {
                    showSuggestions(data.suggestions);
                }
            }
        })
        .catch(error => {
            console.error('Error:', error);
            addErrorMessage(currentLanguage === 'en' 
                ? "Sorry, there was an error processing your request." 
                : "عذرًا، حدث خطأ أثناء معالجة طلبك.");
        });
    }
    
    // Send text message
    function sendTextMessage() {
        const text = textInput.value.trim();
        if (!text) return;
        
        addMessage(text, 'user');
        textInput.value = '';
        processUserInput(text, currentLanguage);
    }
    
    // Initialize the app
    initInterface();
});