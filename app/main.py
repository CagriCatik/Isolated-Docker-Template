from flask import Flask

app = Flask(__name__)

@app.get("/")
def index():
    return "Hello, Offline World!"

def create_app():
    return app

if __name__ == "__main__":
    # Bind to 0.0.0.0 so Docker port publishing works
    app.run(host="0.0.0.0", port=8000)
