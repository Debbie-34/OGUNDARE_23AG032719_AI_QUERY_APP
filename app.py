import os
import sqlite3
from flask import Flask, render_template, request, jsonify
import google.generativeai as genai
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()  # Load GEMINI_API_KEY from .env

web_application = Flask(__name__)

# Configure Gemini AI and use the working model
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
ai_model = genai.GenerativeModel("models/gemini-pro-latest")


def initialize_database():
    """Create the database and table if they don't exist"""
    connection = sqlite3.connect('queries.db')
    cursor = connection.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_queries (
            query_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_question TEXT NOT NULL,
            ai_response TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    connection.commit()
    connection.close()


def save_query_to_db(question_text, response_text):
    """Store user question and AI response in database"""
    connection = sqlite3.connect('queries.db')
    cursor = connection.cursor()
    cursor.execute(
        '''
        INSERT INTO user_queries (user_question, ai_response, timestamp)
        VALUES (?, ?, ?)
    ''',
        (question_text, response_text, datetime.now()),
    )
    connection.commit()
    connection.close()


@web_application.route('/')
def home_page():
    """Serve main HTML page"""
    return render_template('index.html')


@web_application.route('/api/ask', methods=['POST'])
def ask_ai_question():
    """Handle AI question from frontend"""
    try:
        data = request.get_json()
        user_question = data.get('question', '').strip()

        if not user_question:
            return jsonify({'success': False, 'error': 'Please provide a question'}), 400

        # Ask Gemini AI
        response = ai_model.generate_content(user_question)
        ai_answer = response.text

        # Save to DB
        save_query_to_db(user_question, ai_answer)

        return jsonify({'success': True, 'answer': ai_answer})

    except Exception as error:
        return jsonify({'success': False, 'error': str(error)}), 500


@web_application.route('/api/history', methods=['GET'])
def get_query_history():
    """Get last 10 queries"""
    try:
        connection = sqlite3.connect('queries.db')
        cursor = connection.cursor()
        cursor.execute('''
            SELECT user_question, ai_response, timestamp
            FROM user_queries
            ORDER BY query_id DESC
            LIMIT 10
        ''')
        records = cursor.fetchall()
        connection.close()

        history = [
            {
                'question': q,
                'answer': a,
                'time': t
            }
            for (q, a, t) in records
        ]

        return jsonify({'success': True, 'history': history})

    except Exception as error:
        return jsonify({'success': False, 'error': str(error)}), 500


if __name__ == '__main__':
    initialize_database()
    web_application.run(debug=True, host='0.0.0.0', port=5000)
