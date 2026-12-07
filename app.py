
from flask import Flask, render_template_string

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>SMART MARKSHEET STUDIO</title>
    <style>
        body {
            font-family: Arial;
            background: #eef3f9;
            text-align: center;
            padding: 40px;
        }
        .box {
            background: white;
            padding: 30px;
            border-radius: 15px;
            max-width: 650px;
            margin: auto;
            box-shadow: 0 4px 15px #ccc;
        }
        h1 { color: #173d70; }
        .item {
            background: #e5edf8;
            padding: 15px;
            margin: 10px;
            border-radius: 8px;
        }
    </style>
</head>
<body>
    <div class="box">
        <h1>SMART MARKSHEET STUDIO</h1>
        <h3>Result Management Website</h3>
        <div class="item">Admin Dashboard</div>
        <div class="item">Student Management</div>
        <div class="item">Fees Management</div>
        <div class="item">Marks Entry</div>
        <div class="item">Result & Marksheet</div>
        <div class="item">Student Result Portal</div>
        <p>Welcome to our Result Management System</p>
    </div>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

if __name__ == "__main__":
    app.run(debug=True)
