import openai
from dotenv import load_dotenv
import os
import sqlite3
import qrcode
from flask import Flask, render_template_string, request, send_file
from gtts import gTTS

load_dotenv()

# Set OpenAI API key
openai.api_key = os.getenv('OPENAI_API_KEY')

# Initialize Flask app
app = Flask(__name__)

# Database setup
def init_db():
    conn = sqlite3.connect('recipes.db')
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS recipes (
                      id INTEGER PRIMARY KEY AUTOINCREMENT,
                      name TEXT,
                      content TEXT)
                   ''')
    conn.commit()
    conn.close()

init_db()

# Function to generate recipe tutorial with improved details
def generate_tutorial(components):
    response = openai.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": "You are a professional chef assistant."},
            {"role": "user", "content": f"Generate a recipe with: {components}. Include: Name, Funny Name, Difficulty, Time, Steps, and Fun Fact."}
        ]
    )
    return response['choices'][0]['message']['content']

# Function to generate recipe image using DALL·E
def generate_recipe_image(recipe_name):
    response = openai.Image.create(
        prompt=f"A delicious dish of {recipe_name}, beautifully presented.",
        n=1,
        size="512x512"
    )
    return response['data'][0]['url']

# Function to generate QR code for sharing
def generate_qr(recipe_text):
    qr = qrcode.make(recipe_text)
    qr_path = "static/recipe_qr.png"
    qr.save(qr_path)
    return qr_path

# Function to convert text to speech
def generate_audio(recipe_text):
    tts = gTTS(recipe_text, lang='en')
    audio_path = "static/recipe_audio.mp3"
    tts.save(audio_path)
    return audio_path

@app.route('/', methods=['GET', 'POST'])
def home():
    output, image_url, qr_path, audio_path = "", "", "", ""
    if request.method == 'POST':
        components = request.form['components']
        output = generate_tutorial(components)
        
        # Save recipe to DB
        conn = sqlite3.connect('recipes.db')
        cursor = conn.cursor()
        cursor.execute("INSERT INTO recipes (name, content) VALUES (?, ?)", ("Generated Recipe", output))
        conn.commit()
        conn.close()
        
        # Generate image, QR code, and audio
        image_url = generate_recipe_image("Generated Recipe")
        qr_path = generate_qr(output)
        audio_path = generate_audio(output)
    
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Enhanced Recipe Generator</title>
        <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0-alpha1/dist/css/bootstrap.min.css">
        <script>
            function toggleDarkMode() {
                document.body.classList.toggle("dark-mode");
            }
        </script>
        <style>
            .dark-mode { background-color: #121212; color: white; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1 class="my-4">Enhanced Recipe Generator</h1>
            <button onclick="toggleDarkMode()" class="btn btn-secondary mb-3">🌙 Toggle Dark Mode</button>
            <form method="post">
                <input type="text" class="form-control" name="components" placeholder="Enter ingredients" required>
                <button type="submit" class="btn btn-primary mt-2">Generate Recipe</button>
            </form>
            <hr>
            {% if output %}
                <h3>Generated Recipe:</h3>
                <pre>{{ output }}</pre>
                <h3>Recipe Image:</h3>
                <img src="{{ image_url }}" width="300">
                <h3>QR Code:</h3>
                <img src="{{ qr_path }}" width="200">
                <h3>Audio Guide:</h3>
                <audio controls>
                    <source src="{{ audio_path }}" type="audio/mpeg">
                </audio>
            {% endif %}
        </div>
    </body>
    </html>
    ''', output=output, image_url=image_url, qr_path=qr_path, audio_path=audio_path)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8080)
