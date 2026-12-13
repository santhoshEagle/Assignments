from fastapi import FastAPI

app = FastAPI(title="My First FastAPI App")


@app.get("/")
def read_root():
    return {
        "message": "Welcome to my FastAPI app!",
        "status": "running",
    }


@app.get("/greet/{name}")
def greet_user(name: str):
    return {
        "greeting": f"Hello, {name}!",
        "received_name": name,
    }