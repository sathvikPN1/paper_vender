from flask import Flask, render_template, request, redirect, url_for, flash
import os
import time
from werkzeug.utils import secure_filename
import subprocess

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
ALLOWED_EXTENSIONS = {'pdf'}
HISTORY_FILE = os.path.join(os.path.dirname(__file__), 'print_history.txt')

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.secret_key = 'printstation_secret_key'  # Needed for flashing messages

# Ensure uploads folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        # Validate form fields
        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['file']
        start_page = request.form.get('start_page', type=int)
        end_page = request.form.get('end_page', type=int)
        print_mode = request.form.get('print_mode', 'black')
        copies = request.form.get('copies', type=int)
        if not file or file.filename == '':
            flash('No selected file')
            return redirect(request.url)
        if not allowed_file(file.filename):
            flash('Only PDF files are allowed')
            return redirect(request.url)
        if not start_page or not end_page or start_page < 1 or end_page < start_page:
            flash('Invalid page range')
            return redirect(request.url)
        if not copies or copies < 1:
            flash('Invalid number of copies')
            return redirect(request.url)

        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        # Print using lp
        try:
            print_cmd = [
                'lp',
            ]
            if print_mode == 'black':
                print_cmd += ['-o', 'greyscale']
            print_cmd += ['-n', str(copies), '-P', f'{start_page}-{end_page}', filepath]
            subprocess.run(print_cmd, check=True)
        except Exception as e:
            flash(f'Printing failed: {e}')
            os.remove(filepath)
            return redirect(request.url)

        # Log print job
        with open(HISTORY_FILE, 'a') as log:
            timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
            log.write(f'{timestamp}\t{filename}\t{start_page}-{end_page}\t{print_mode}\t{copies}\n')

        # Delete file after printing
        os.remove(filepath)
        flash('Print job sent successfully!')
        return redirect(url_for('index'))
    return render_template('index.html')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
