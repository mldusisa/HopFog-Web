from fastapi import FastAPI, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles

from sqlalchemy.orm import Session
from sqlalchemy.orm import aliased

from sqlalchemy import text


from database.connection import engine
from database.models import Base
from database.models import Message, MessageRecipient, User
from database.deps import get_db


from app.routes.users import router as users_router
from app.routes.messages import router as messages_router


app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

app.include_router(users_router)
app.include_router(messages_router)

@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)

@app.get("/", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/register", response_class=HTMLResponse)
def register(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    Sender = aliased(User)
    Recipient = aliased(User)

    rows = (
        db.query(
            Message.id,
            Message.body,
            Message.created_at,
            Sender.username.label("sender"),
            Recipient.username.label("recipient"),
        )
        .join(Sender, Sender.id == Message.sender_id)
        .join(MessageRecipient, MessageRecipient.message_id == Message.id)
        .join(Recipient, Recipient.id == MessageRecipient.user_id)
        .order_by(Message.created_at.desc())
        .all()
    )

    messages = {}
    for r in rows:
        if r.id not in messages:
            messages[r.id] = {
                "id": r.id,
                "from": r.sender,
                "to": [],
                "message": r.body,
                "date": r.created_at,
            }
        messages[r.id]["to"].append(r.recipient)

    return templates.TemplateResponse(
        "dashboard.html",
        {"request": request, "messages": list(messages.values())}
    )

@app.get("/users", response_class=HTMLResponse)
def users(request: Request):
    return templates.TemplateResponse("user.html", {"request": request})

@app.get("/logs", response_class=HTMLResponse)
def logs(request: Request):
    return templates.TemplateResponse("logs.html", {"request": request})

@app.get("/test-db")
def test_db():
    return {"ok": True, "db_file": "capstone.db (SQLite)"}

@app.get("/db-ping")
def db_ping(db: Session = Depends(get_db)):
    return {"db_ok": db.execute(text("SELECT 1")).scalar()}