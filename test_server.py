from flask import Flask
app = Flask(__name__)

@app.route("/")
def home():
    return "Server working!"

app.run(host="127.0.0.1", port=9000)
