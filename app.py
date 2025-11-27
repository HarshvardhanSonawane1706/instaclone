import os
import secrets
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///instaclone.db')
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

# Initialize extensions
db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    profile_pic = db.Column(db.String(200), default='default.jpg')
    bio = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    posts = db.relationship('Post', backref='author', lazy=True)
    likes = db.relationship('Like', backref='user', lazy=True)
    comments = db.relationship('Comment', backref='user', lazy=True)
    sent_messages = db.relationship('Message', foreign_keys='Message.sender_id', backref='sender', lazy=True)
    received_messages = db.relationship('Message', foreign_keys='Message.receiver_id', backref='receiver', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    image_url = db.Column(db.String(200), nullable=False)
    caption = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    likes = db.relationship('Like', backref='post', lazy=True, cascade='all, delete-orphan')
    comments = db.relationship('Comment', backref='post', lazy=True, cascade='all, delete-orphan')

class Like(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    post_id = db.Column(db.Integer, db.ForeignKey('post.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def save_picture(file):
    """Save picture without resizing"""
    random_hex = secrets.token_hex(8)
    _, f_ext = os.path.splitext(file.filename)
    picture_fn = random_hex + f_ext
    picture_path = os.path.join(app.config['UPLOAD_FOLDER'], picture_fn)
    
    # Create uploads directory if it doesn't exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Save file directly without resizing
    file.save(picture_path)
    
    return picture_fn

def create_sample_data():
    """Create sample users, posts, and messages"""
    # Check if sample data already exists
    if User.query.filter_by(username='alice_wonder').first():
        return
    
    print("Creating sample data...")
    
    # Create sample users
    users_data = [
        {'username': 'alice_wonder', 'email': 'alice@example.com', 'password': 'password123', 'bio': 'Photography enthusiast 📸'},
        {'username': 'bob_builder', 'email': 'bob@example.com', 'password': 'password123', 'bio': 'Building dreams 🏗️'},
        {'username': 'charlie_tech', 'email': 'charlie@example.com', 'password': 'password123', 'bio': 'Tech geek 💻'},
        {'username': 'diana_art', 'email': 'diana@example.com', 'password': 'password123', 'bio': 'Artist 🎨'},
    ]
    
    users = []
    for user_data in users_data:
        user = User(
            username=user_data['username'],
            email=user_data['email'],
            bio=user_data['bio']
        )
        user.set_password(user_data['password'])
        db.session.add(user)
        users.append(user)
    
    db.session.commit()
    
    # Create sample posts with captions
    posts_data = [
        {'username': 'alice_wonder', 'image': 'sample1.jpg', 'caption': 'Beautiful sunset at the beach! 🌅 #sunset #beach'},
        {'username': 'alice_wonder', 'image': 'sample2.jpg', 'caption': 'Morning coffee and good vibes ☕'},
        {'username': 'bob_builder', 'image': 'sample3.jpg', 'caption': 'New project coming along nicely! 🏠'},
        {'username': 'bob_builder', 'image': 'sample4.jpg', 'caption': 'City views from the top 🌆'},
        {'username': 'charlie_tech', 'image': 'sample5.jpg', 'caption': 'My new setup is complete! 💻'},
        {'username': 'charlie_tech', 'image': 'sample6.jpg', 'caption': 'Working from my favorite cafe today ☕'},
        {'username': 'diana_art', 'image': 'sample7.jpg', 'caption': 'New painting in progress 🎨'},
        {'username': 'diana_art', 'image': 'sample8.jpg', 'caption': 'Art gallery visit today! ✨'},
    ]
    
    for post_data in posts_data:
        user = User.query.filter_by(username=post_data['username']).first()
        if user:
            post = Post(
                image_url=post_data['image'],
                caption=post_data['caption'],
                author=user
            )
            db.session.add(post)
    
    db.session.commit()
    
    # Create sample likes
    posts = Post.query.all()
    for post in posts:
        # Each post gets likes from 2-3 random users
        import random
        likers = random.sample(users, min(3, len(users)))
        for liker in likers:
            if liker != post.author:  # Don't like own posts for sample data
                like = Like(user_id=liker.id, post_id=post.id)
                db.session.add(like)
    
    # Create sample comments
    comments_data = [
        "Wow, this is amazing!",
        "Great shot! 📸",
        "Love this! ❤️",
        "Beautiful!",
        "Awesome work!",
        "So inspiring!",
        "This is fantastic!",
        "Great composition!",
    ]
    
    for post in posts:
        # Each post gets 2-3 random comments
        commenters = random.sample(users, min(3, len(users)))
        for i, commenter in enumerate(commenters):
            if commenter != post.author:  # Don't comment on own posts for sample data
                comment = Comment(
                    content=comments_data[(post.id + i) % len(comments_data)],
                    user_id=commenter.id,
                    post_id=post.id
                )
                db.session.add(comment)
    
    # Create sample messages
    messages_data = [
        {'sender': 'alice_wonder', 'receiver': 'bob_builder', 'content': 'Hey Bob! How are you doing?'},
        {'sender': 'bob_builder', 'receiver': 'alice_wonder', 'content': 'Hi Alice! Im good, just working on a new project. How about you?'},
        {'sender': 'alice_wonder', 'receiver': 'bob_builder', 'content': 'Thats awesome! Im just enjoying some photography. Want to grab coffee sometime?'},
        {'sender': 'charlie_tech', 'receiver': 'diana_art', 'content': 'Hi Diana! Love your latest artwork!'},
        {'sender': 'diana_art', 'receiver': 'charlie_tech', 'content': 'Thank you Charlie! Means a lot coming from you!'},
        {'sender': 'charlie_tech', 'receiver': 'diana_art', 'content': 'We should collaborate on a tech-art project sometime!'},
    ]
    
    for msg_data in messages_data:
        sender = User.query.filter_by(username=msg_data['sender']).first()
        receiver = User.query.filter_by(username=msg_data['receiver']).first()
        if sender and receiver:
            message = Message(
                content=msg_data['content'],
                sender_id=sender.id,
                receiver_id=receiver.id
            )
            db.session.add(message)
    
    db.session.commit()
    print("Sample data created successfully!")

# Routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('feed'))
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('feed'))
    
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        # Validation
        if len(username) < 3:
            flash('Username must be at least 3 characters long', 'error')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('Email already exists', 'error')
            return render_template('register.html')
        
        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        flash('Account created successfully! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('feed'))
    
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            next_page = request.args.get('next')
            flash(f'Welcome back, {username}!', 'success')
            return redirect(next_page) if next_page else redirect(url_for('feed'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('index'))

@app.route('/feed')
@login_required
def feed():
    posts = Post.query.order_by(Post.created_at.desc()).all()
    return render_template('feed.html', posts=posts)

@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    if request.method == 'POST':
        if 'image' not in request.files:
            flash('No file selected', 'error')
            return redirect(request.url)
        
        file = request.files['image']
        caption = request.form['caption']
        
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(request.url)
        
        # Check file extension
        allowed_extensions = {'png', 'jpg', 'jpeg', 'gif'}
        if '.' in file.filename and file.filename.rsplit('.', 1)[1].lower() in allowed_extensions:
            filename = save_picture(file)
            post = Post(image_url=filename, caption=caption, author=current_user)
            db.session.add(post)
            db.session.commit()
            flash('Post uploaded successfully!', 'success')
            return redirect(url_for('feed'))
        else:
            flash('Invalid file type. Please upload an image.', 'error')
    
    return render_template('upload.html')

@app.route('/profile/update', methods=['POST'])
@login_required
def update_profile():
    if request.method == 'POST':
        # Handle profile picture upload
        if 'profile_pic' in request.files:
            file = request.files['profile_pic']
            if file.filename != '':
                filename = save_picture(file)
                current_user.profile_pic = filename
        
        # Update other fields
        current_user.full_name = request.form.get('full_name', current_user.username)
        current_user.username = request.form.get('username', current_user.username)
        current_user.website = request.form.get('website', '')
        current_user.bio = request.form.get('bio', '')
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return jsonify({'success': True})
    
    return jsonify({'success': False, 'error': 'Invalid request'})

@app.route('/profile/<username>')
@login_required
def profile(username):
    user = User.query.filter_by(username=username).first_or_404()
    posts = Post.query.filter_by(user_id=user.id).order_by(Post.created_at.desc()).all()
    return render_template('profile.html', user=user, posts=posts)

@app.route('/like/<int:post_id>', methods=['POST'])
@login_required
def like_post(post_id):
    post = Post.query.get_or_404(post_id)
    like = Like.query.filter_by(user_id=current_user.id, post_id=post_id).first()
    
    if like:
        db.session.delete(like)
        db.session.commit()
        return jsonify({'liked': False, 'likes_count': len(post.likes)})
    else:
        like = Like(user_id=current_user.id, post_id=post_id)
        db.session.add(like)
        db.session.commit()
        return jsonify({'liked': True, 'likes_count': len(post.likes)})

@app.route('/comment/<int:post_id>', methods=['POST'])
@login_required
def add_comment(post_id):
    content = request.json.get('content')
    if content:
        comment = Comment(content=content, user_id=current_user.id, post_id=post_id)
        db.session.add(comment)
        db.session.commit()
        return jsonify({
            'success': True,
            'comment': {
                'content': content,
                'username': current_user.username,
                'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M')
            }
        })
    return jsonify({'success': False})

# Chat Routes
@app.route('/messages')
@login_required
def messages():
    # Get all users that current user has conversations with
    sent_to = db.session.query(Message.receiver_id).filter_by(sender_id=current_user.id).distinct()
    received_from = db.session.query(Message.sender_id).filter_by(receiver_id=current_user.id).distinct()
    
    user_ids = set([id[0] for id in sent_to] + [id[0] for id in received_from])
    conversations = []
    
    for user_id in user_ids:
        user = User.query.get(user_id)
        last_message = Message.query.filter(
            ((Message.sender_id == current_user.id) & (Message.receiver_id == user_id)) |
            ((Message.sender_id == user_id) & (Message.receiver_id == current_user.id))
        ).order_by(Message.created_at.desc()).first()
        
        unread_count = Message.query.filter_by(sender_id=user_id, receiver_id=current_user.id, is_read=False).count()
        
        conversations.append({
            'user': user,
            'last_message': last_message,
            'unread_count': unread_count
        })
    
    # Sort by last message time
    conversations.sort(key=lambda x: x['last_message'].created_at, reverse=True)
    
    return render_template('messages.html', conversations=conversations)

@app.route('/messages/<int:user_id>')
@login_required
def chat(user_id):
    other_user = User.query.get_or_404(user_id)
    
    # Mark messages as read
    Message.query.filter_by(sender_id=user_id, receiver_id=current_user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    
    # Get conversation
    messages = Message.query.filter(
        ((Message.sender_id == current_user.id) & (Message.receiver_id == user_id)) |
        ((Message.sender_id == user_id) & (Message.receiver_id == current_user.id))
    ).order_by(Message.created_at.asc()).all()
    
    return render_template('chat.html', other_user=other_user, messages=messages)

@app.route('/send_message/<int:receiver_id>', methods=['POST'])
@login_required
def send_message(receiver_id):
    content = request.json.get('content')
    if content:
        message = Message(
            content=content,
            sender_id=current_user.id,
            receiver_id=receiver_id
        )
        db.session.add(message)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': {
                'content': content,
                'created_at': message.created_at.strftime('%Y-%m-%d %H:%M'),
                'is_sender': True
            }
        })
    return jsonify({'success': False})

@app.route('/users')
@login_required
def users_list():
    search = request.args.get('search', '')
    if search:
        users = User.query.filter(User.username.contains(search)).filter(User.id != current_user.id).all()
    else:
        users = User.query.filter(User.id != current_user.id).all()
    
    return jsonify([{
        'id': user.id,
        'username': user.username,
        'profile_pic': user.profile_pic
    } for user in users])

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)