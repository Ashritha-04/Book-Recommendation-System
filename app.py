from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this'

# Database setup
def init_db():
    conn = sqlite3.connect('books.db')
    c = conn.cursor()
    
    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  username TEXT UNIQUE NOT NULL,
                  email TEXT UNIQUE NOT NULL,
                  password_hash TEXT NOT NULL,
                  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
    
    # Books table
    c.execute('''CREATE TABLE IF NOT EXISTS books
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  title TEXT NOT NULL,
                  author TEXT NOT NULL,
                  genre TEXT NOT NULL,
                  mood TEXT NOT NULL,
                  description TEXT,
                  rating REAL DEFAULT 0.0)''')
    
    # User recommendations history
    c.execute('''CREATE TABLE IF NOT EXISTS recommendations
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  book_id INTEGER,
                  mood TEXT,
                  recommended_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                  FOREIGN KEY (user_id) REFERENCES users (id),
                  FOREIGN KEY (book_id) REFERENCES books (id))''')
    
    # Sample books data
    sample_books = [
        ('The Alchemist', 'Paulo Coelho', 'Fiction', 'adventurous', 'A young shepherd\'s journey to fulfill his dreams', 4.5),
        ('To Kill a Mockingbird', 'Harper Lee', 'Fiction', 'thoughtful', 'A story of racial injustice and moral growth', 4.8),
        ('Pride and Prejudice', 'Jane Austen', 'Romance', 'romantic', 'A classic tale of love and social expectations', 4.6),
        ('The Hobbit', 'J.R.R. Tolkien', 'Fantasy', 'adventurous', 'Bilbo Baggins\' unexpected journey', 4.7),
        ('1984', 'George Orwell', 'Dystopian', 'dark', 'A dystopian vision of totalitarian control', 4.4),
        ('The Great Gatsby', 'F. Scott Fitzgerald', 'Fiction', 'melancholic', 'The American Dream in the Jazz Age', 4.2),
        ('Harry Potter and the Sorcerer\'s Stone', 'J.K. Rowling', 'Fantasy', 'magical', 'A young wizard\'s first year at Hogwarts', 4.9),
        ('The Catcher in the Rye', 'J.D. Salinger', 'Fiction', 'rebellious', 'A teenager\'s journey through New York City', 4.0),
        ('Gone Girl', 'Gillian Flynn', 'Thriller', 'dark', 'A psychological thriller about a missing wife', 4.3),
        ('The Fault in Our Stars', 'John Green', 'Romance', 'emotional', 'A love story between two teenagers with cancer', 4.5),
        ('Educated', 'Tara Westover', 'Memoir', 'inspiring', 'A memoir about education and family', 4.7),
        ('Becoming', 'Michelle Obama', 'Biography', 'inspiring', 'The former First Lady\'s memoir', 4.8),
        ('The Silent Patient', 'Alex Michaelides', 'Thriller', 'mysterious', 'A psychotherapist\'s obsession with treating a patient', 4.1),
        ('Where the Crawdads Sing', 'Delia Owens', 'Fiction', 'peaceful', 'A coming-of-age story set in the marshes', 4.6),
        ('Atomic Habits', 'James Clear', 'Self-Help', 'motivated', 'Building good habits and breaking bad ones', 4.7),
        ('The Midnight Library', 'Matt Haig', 'Fiction', 'reflective', 'A library between life and death', 4.4),
        ('Dune', 'Frank Herbert', 'Science Fiction', 'epic', 'A epic tale of politics and survival on a desert planet', 4.5),
        ('The Seven Husbands of Evelyn Hugo', 'Taylor Jenkins Reid', 'Fiction', 'dramatic', 'A reclusive Hollywood icon\'s life story', 4.6),
        ('Circe', 'Madeline Miller', 'Mythology', 'magical', 'The story of the Greek goddess Circe', 4.5),
        ('The Handmaid\'s Tale', 'Margaret Atwood', 'Dystopian', 'dark', 'A dystopian tale of women\'s oppression', 4.3)
    ]
    
    # Insert sample books if table is empty
    c.execute('SELECT COUNT(*) FROM books')
    if c.fetchone()[0] == 0:
        c.executemany('INSERT INTO books (title, author, genre, mood, description, rating) VALUES (?, ?, ?, ?, ?, ?)', sample_books)
    
    conn.commit()
    conn.close()

# Initialize database
init_db()

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if not username or not email or not password:
            flash('All fields are required!')
            return render_template('register.html')
        
        conn = sqlite3.connect('books.db')
        c = conn.cursor()
        
        # Check if user already exists
        c.execute('SELECT id FROM users WHERE username = ? OR email = ?', (username, email))
        if c.fetchone():
            flash('Username or email already exists!')
            conn.close()
            return render_template('register.html')
        
        # Create new user
        password_hash = generate_password_hash(password)
        c.execute('INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)',
                  (username, email, password_hash))
        conn.commit()
        conn.close()
        
        flash('Registration successful! Please login.')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = sqlite3.connect('books.db')
        c = conn.cursor()
        c.execute('SELECT id, username, password_hash FROM users WHERE username = ?', (username,))
        user = c.fetchone()
        conn.close()
        
        if user and check_password_hash(user[2], password):
            session['user_id'] = user[0]
            session['username'] = user[1]
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password!')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Get recent recommendations
    conn = sqlite3.connect('books.db')
    c = conn.cursor()
    c.execute('''SELECT b.title, b.author, b.genre, r.mood, r.recommended_at 
                 FROM recommendations r 
                 JOIN books b ON r.book_id = b.id 
                 WHERE r.user_id = ? 
                 ORDER BY r.recommended_at DESC LIMIT 5''', (session['user_id'],))
    recent_recommendations = c.fetchall()
    conn.close()
    
    return render_template('dashboard.html', recent_recommendations=recent_recommendations)

@app.route('/recommend', methods=['GET', 'POST'])
def recommend():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        mood = request.form['mood']
        
        conn = sqlite3.connect('books.db')
        c = conn.cursor()
        
        # Get books matching the mood
        c.execute('SELECT * FROM books WHERE mood = ? ORDER BY rating DESC LIMIT 5', (mood,))
        books = c.fetchall()
        
        # Save recommendations to history
        for book in books:
            c.execute('INSERT INTO recommendations (user_id, book_id, mood) VALUES (?, ?, ?)',
                      (session['user_id'], book[0], mood))
        
        conn.commit()
        conn.close()
        
        return render_template('recommendations.html', books=books, mood=mood)
    
    return render_template('recommend.html')

@app.route('/api/books/<mood>')
def api_books_by_mood(mood):
    conn = sqlite3.connect('books.db')
    c = conn.cursor()
    c.execute('SELECT title, author, genre, description, rating FROM books WHERE mood = ? ORDER BY rating DESC', (mood,))
    books = c.fetchall()
    conn.close()
    
    book_list = []
    for book in books:
        book_list.append({
            'title': book[0],
            'author': book[1],
            'genre': book[2],
            'description': book[3],
            'rating': book[4]
        })
    
    return jsonify(book_list)

if __name__ == '__main__':
    app.run(debug=True)