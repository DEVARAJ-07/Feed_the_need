from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, render_template, request, redirect, url_for, session
import pandas as pd
import os
from flask.json.provider import JSONProvider
from json import JSONEncoder
import numpy as np
import json
from uuid import uuid4

app = Flask(__name__, template_folder='templates')
app.secret_key = 'development-key-123'

class CustomJSONEncoder(JSONEncoder):
    def default(self, obj):
        try:
            if pd.api.types.is_integer(obj):
                return int(obj)
            return super().default(obj)
        except:
            return str(obj)
app.json_encoder = CustomJSONEncoder

# File paths
USERS_FILE = 'users.xlsx'
ORDERS_FILE = 'orders.xlsx'
CONTACTS_FILE = 'contacts.xlsx'

if not os.path.exists(USERS_FILE):
    df = pd.DataFrame(columns=['id', 'name', 'email', 'password'])
    with pd.ExcelWriter(USERS_FILE, engine='openpyxl') as writer:
        df.to_excel(writer, index=False)

# Initialize files
for file in [USERS_FILE, ORDERS_FILE, CONTACTS_FILE]:
    if not os.path.exists(file):
        pd.DataFrame().to_excel(file, index=False)

def get_next_id(file_path, id_column='id'):
    df = pd.read_excel(file_path)
    return len(df) + 1

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        df = pd.read_excel(USERS_FILE, engine='openpyxl')
        user = df[df['email'] == email]
        
        if not user.empty and check_password_hash(user.iloc[0]['password'], password):
            session['user_id'] = int(user.iloc[0]['id'])
            return redirect(url_for('home'))
        
        return "Invalid credentials"
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        try:
            name = request.form['name']
            email = request.form['email']
            raw_password = request.form['password']
            
            # This is the critical line - ensure generate_password_hash is used
            hashed_password = generate_password_hash(raw_password)
            
            df = pd.read_excel(USERS_FILE, engine='openpyxl')
            
            if email in df['email'].values:
                return "Email already exists"
            
            new_id = len(df) + 1
            new_user = pd.DataFrame([[new_id, name, email, hashed_password]],
                                  columns=['id', 'name', 'email', 'password'])
            
            df = pd.concat([df, new_user], ignore_index=True)
            df.to_excel(USERS_FILE, index=False, engine='openpyxl')
            
            return redirect(url_for('login'))
            
        except Exception as e:
            return f"Error: {str(e)}"
    
    return render_template('signup.html')

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/submit_order', methods=['POST'])
def submit_order():
    order_data = {
        'id': get_next_id(ORDERS_FILE),
        'user_id': session.get('user_id'),
        'name': request.form['name'],
        'phone': request.form['phone'],
        'address': request.form['address'],
        'quantity': request.form['quantity'],
        'time': request.form['time'],
        'status': 'Pending'
    }
    
    df = pd.read_excel(ORDERS_FILE)
    new_order = pd.DataFrame([order_data])
    df = pd.concat([df, new_order], ignore_index=True)
    df.to_excel(ORDERS_FILE, index=False)
    
    return redirect(url_for('order_confirmation'))

@app.route('/order_confirmation')
def order_confirmation():
    return render_template('order_confirmation.html')

@app.route('/submit_contact', methods=['POST'])
def submit_contact():
    contact_data = {
        'id': get_next_id(CONTACTS_FILE),
        'name': request.form['name'],
        'email': request.form['email'],
        'message': request.form['message'],
        'timestamp': pd.Timestamp.now()
    }
    
    df = pd.read_excel(CONTACTS_FILE)
    new_contact = pd.DataFrame([contact_data])
    df = pd.concat([df, new_contact], ignore_index=True)
    df.to_excel(CONTACTS_FILE, index=False)
    
    return redirect(url_for('contact_success'))

@app.route('/contact_success')
def contact_success():
    return render_template('contact_success.html')


if __name__ == '__main__':
    app.run(debug=True, port=5001)

