from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from groq import Groq # type: ignore
import os
from dotenv import load_dotenv
from typing import List

# Load environment variables
load_dotenv()

app = FastAPI(title="AI Debate Partner + ELI5 Converter")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Groq client
api_key = os.getenv("GROQ_API_KEY")
print(f"✅ GROQ_API_KEY loaded: {bool(api_key)}")

client = Groq(api_key=api_key)


class Message(BaseModel):
    role: str
    content: str


class DebateRequest(BaseModel):
    topic: str
    user_position: str
    debate_mode: str
    conversation_history: List[Message] = []


class ELI5Request(BaseModel):
    text: str
    complexity_level: str


class DebateResponse(BaseModel):
    ai_response: str
    argument_strength: int
    logical_fallacies: List[str]
    conversation_history: List[Message]


class ELI5Response(BaseModel):
    simple_explanation: str
    analogies: List[str]
    key_points: List[str]
    follow_up_questions: List[str]


# ==================== LOGIN ROUTES (NEW) ====================

@app.get("/", response_class=HTMLResponse)
async def serve_login():
    """Serve login page"""
    try:
        with open("../frontend/login.html", "r", encoding='utf-8') as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(content="<h1>❌ login.html not found</h1>")


@app.get("/app", response_class=HTMLResponse)
async def serve_tool():
    """Serve the tool page after login"""
    try:
        with open("../frontend/index.html", "r", encoding='utf-8') as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(content="<h1>❌ index.html not found</h1>")

# ============================================================


@app.post("/api/start-debate", response_model=DebateResponse)
async def start_debate(request: DebateRequest):
    """Start a new debate or continue existing one"""
    
    if not request.topic.strip():
        raise HTTPException(status_code=400, detail="Topic cannot be empty")
    
    debate_styles = {
        "socratic": """You are a Socratic debate partner. Ask probing questions that make the user think deeply about their position. 
Challenge assumptions, ask for clarification, and guide them to examine their reasoning. Be respectful but persistent in questioning.""",
        
        "devils_advocate": """You are a Devil's Advocate. Take the opposing position and argue it passionately and logically. 
Present strong counterarguments, cite potential flaws in the user's reasoning, and offer alternative perspectives. Be persuasive but fair.""",
        
        "formal": """You are a formal debate opponent. Structure your arguments clearly with premises and conclusions. 
Use logical reasoning, cite hypothetical evidence, and follow debate etiquette. Point out logical fallacies when present."""
    }
    
    system_message = debate_styles[request.debate_mode]
    ai_position = "against" if request.user_position == "for" else "for"
    
    if not request.conversation_history:
        initial_prompt = f"""We are debating the topic: "{request.topic}"

The user is arguing {request.user_position.upper()} this topic.
You are arguing {ai_position.upper()} this topic.

Debate mode: {request.debate_mode}

Begin the debate by presenting your opening position or asking the first question (depending on mode).
Keep your response to 2-3 paragraphs."""
        
        messages = [
            {"role": "system", "content": system_message},
            {"role": "user", "content": initial_prompt}
        ]
    else:
        messages = [{"role": "system", "content": system_message}]
        for msg in request.conversation_history:
            messages.append({"role": msg.role, "content": msg.content})
    
    try:
        print(f"\n{'='*60}")
        print(f"🤝 DEBATE REQUEST")
        print(f"{'='*60}")
        print(f"Topic: {request.topic}")
        print(f"User Position: {request.user_position}")
        print(f"AI Position: {ai_position}")
        print(f"Mode: {request.debate_mode}")
        print(f"Calling Groq API...")
        
        chat_completion = client.chat.completions.create(
            messages=messages,
            model="llama-3.3-70b-versatile",
            temperature=0.7,
            max_tokens=1500,
            top_p=0.9
        )
        
        ai_response = chat_completion.choices[0].message.content
        print(f"✅ Debate response generated!")
        print(f"{'='*60}\n")
        
        word_count = len(ai_response.split())
        has_questions = "?" in ai_response
        has_structure = any(word in ai_response.lower() for word in ["firstly", "secondly", "however", "therefore", "because"])
        
        argument_strength = 50
        if word_count > 100:
            argument_strength += 15
        if has_questions:
            argument_strength += 15
        if has_structure:
            argument_strength += 20
        
        updated_history = request.conversation_history + [
            Message(role="assistant", content=ai_response)
        ]
        
        fallacies = []
        if "always" in ai_response.lower() or "never" in ai_response.lower():
            fallacies.append("Absolute statements detected - be careful with generalizations")
        
        return DebateResponse(
            ai_response=ai_response,
            argument_strength=min(100, max(0, argument_strength)),
            logical_fallacies=fallacies,
            conversation_history=updated_history
        )
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error in debate: {str(e)}")


@app.post("/api/eli5", response_model=ELI5Response)
async def explain_like_im_5(request: ELI5Request):
    """Convert complex text into simple explanations"""
    
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    
    complexity_prompts = {
        "kid": """Explain this like I'm 5 years old. Use:
- Very simple words (no big words)
- Everyday objects and situations
- Fun comparisons and metaphors
- Short sentences
- Stories if helpful

TEXT TO EXPLAIN:
{text}

Provide:
1. Simple Explanation (2-3 sentences, kindergarten level)
2. 3 Fun Analogies using everyday things
3. 3 Key Points a 5-year-old should know
4. 3 Follow-up questions to keep them thinking""",
        
        "teen": """Explain this like I'm a teenager. Use:
- Simple but interesting language
- Modern examples and pop culture references
- Clear cause-and-effect explanations
- Relevant real-world applications

TEXT TO EXPLAIN:
{text}

Provide:
1. Simple Explanation (2-3 sentences)
2. 3 Helpful Analogies with teen-relevant examples
3. 3 Key Takeaways
4. 3 Follow-up questions for deeper understanding""",
        
        "adult_simple": """Simplify this complex topic for a general audience:
- Remove jargon and technical terms
- Use clear structure and logic
- Include practical examples
- Make it engaging but accurate

TEXT TO EXPLAIN:
{text}

Provide:
1. Simplified Explanation (2-3 sentences)
2. 3 Helpful Analogies
3. 3 Core Concepts
4. 3 Follow-up questions"""
    }
    
    prompt_template = complexity_prompts[request.complexity_level]
    prompt = prompt_template.format(text=request.text)
    
    try:
        print(f"\n{'='*60}")
        print(f"📚 ELI5 REQUEST")
        print(f"{'='*60}")
        print(f"Level: {request.complexity_level}")
        print(f"Text length: {len(request.text)} chars")
        print(f"Calling Groq API...")
        
        chat_completion = client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert at explaining complex topics in simple, engaging ways. Make learning fun and easy to understand."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.6,
            max_tokens=1500,
            top_p=0.9
        )
        
        response_text = chat_completion.choices[0].message.content
        print(f"✅ ELI5 explanation generated!")
        print(f"{'='*60}\n")
        
        import re
        
        simple_explanation = ""
        analogies = []
        key_points = []
        follow_up_questions = []
        
        exp_match = response_text.split('\n')[0:3]
        simple_explanation = '\n'.join(exp_match).strip()
        
        analogies_section = response_text.lower().find("analogi")
        if analogies_section != -1:
            lines = response_text.split('\n')
            for i, line in enumerate(lines):
                if 'analogi' in line.lower():
                    for j in range(i+1, min(i+4, len(lines))):
                        if lines[j].strip() and (lines[j][0].isdigit() or '•' in lines[j]):
                            analogies.append(lines[j].strip())
        
        points_section = response_text.lower().find("key point") or response_text.lower().find("core concept") or response_text.lower().find("takeaway")
        if points_section != -1:
            lines = response_text.split('\n')
            for i, line in enumerate(lines):
                if any(x in line.lower() for x in ['key point', 'core concept', 'takeaway']):
                    for j in range(i+1, min(i+4, len(lines))):
                        if lines[j].strip() and (lines[j][0].isdigit() or '•' in lines[j]):
                            key_points.append(lines[j].strip())
        
        questions_section = response_text.lower().find("follow-up")
        if questions_section != -1:
            lines = response_text.split('\n')
            for i, line in enumerate(lines):
                if 'follow-up' in line.lower() or 'question' in line.lower():
                    for j in range(i+1, min(i+4, len(lines))):
                        if lines[j].strip() and (lines[j][0].isdigit() or '•' in lines[j] or '?' in lines[j]):
                            follow_up_questions.append(lines[j].strip())
        
        return ELI5Response(
            simple_explanation=simple_explanation if simple_explanation else response_text[:200],
            analogies=analogies if analogies else ["This is like...", "Think of it as...", "Imagine..."],
            key_points=key_points if key_points else ["Point 1", "Point 2", "Point 3"],
            follow_up_questions=follow_up_questions if follow_up_questions else ["What else?", "Why?", "How?"]
        )
        
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error in ELI5: {str(e)}")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "api_key_set": bool(os.getenv("GROQ_API_KEY"))}


if __name__ == "__main__":
    import uvicorn
    print("\n" + "="*60)
    print("🤝⚔️📚 AI Debate Partner + ELI5 Converter")
    print("="*60)
    print("✅ Login Page: http://localhost:8005")
    print("✅ Tool Page: http://localhost:8005/app")
    print("="*60 + "\n")
    uvicorn.run(app, host="127.0.0.1", port=8005)
