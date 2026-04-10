from flask import Flask, render_template, request, redirect
from flask_sqlalchemy import SQLAlchemy
import string
import random
import validators

app = Flask(__name__)

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///urls.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


# Database model
class URL(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    original_url = db.Column(db.String(500), nullable=False, unique=True)
    short_code = db.Column(db.String(10), unique=True, nullable=False)

    def __repr__(self):
        return f"<URL {self.original_url}>"


# Function to generate unique short code
def generate_short_code(length=6):
    characters = string.ascii_letters + string.digits

    while True:
        short_code = ''.join(random.choice(characters) for _ in range(length))
        existing_url = URL.query.filter_by(short_code=short_code).first()

        if not existing_url:
            return short_code


@app.route('/', methods=['GET', 'POST'])
def index():
    short_url = None
    error = None

    if request.method == 'POST':
        original_url = request.form.get('url').strip()

        # If user enters url without http/https, add https:// automatically
        if not original_url.startswith(('http://', 'https://')):
            original_url = 'https://' + original_url

        # Validate URL
        if not validators.url(original_url):
            error = "Please enter a valid URL."
        else:
            # Check if URL already exists in DB
            existing_url = URL.query.filter_by(original_url=original_url).first()

            if existing_url:
                short_url = request.host_url + existing_url.short_code
            else:
                short_code = generate_short_code()
                new_url = URL(original_url=original_url, short_code=short_code)

                db.session.add(new_url)
                db.session.commit()

                short_url = request.host_url + short_code

    return render_template('index.html', short_url=short_url, error=error)


@app.route('/<short_code>')
def redirect_url(short_code):
    url = URL.query.filter_by(short_code=short_code).first_or_404()
    return redirect(url.original_url)


@app.route('/history')
def history():
    urls = URL.query.order_by(URL.id.desc()).all()
    return render_template('history.html', urls=urls)


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)