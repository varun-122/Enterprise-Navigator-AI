# ...existing code...
from fastapi import APIRouter, Request, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.agent.orchestrator import answer_question
from app.embeddings import embed_text
from app.database import get_db
from app.models import ChatMessage

router = APIRouter()

class ChatRequest(BaseModel):
    question: str
    session_id: str = "default_session"

@router.post("/chat")
def chat(req: ChatRequest, db: Session = Depends(get_db)):
    # Save user message
    user_msg = ChatMessage(session_id=req.session_id, sender="human", content=req.question)
    db.add(user_msg)
    db.commit()

    answer = answer_question(req.question, embed_text, req.session_id)

    # Save ai message
    ai_msg = ChatMessage(session_id=req.session_id, sender="ai", content=answer)
    db.add(ai_msg)
    db.commit()

    return {"answer": answer}
