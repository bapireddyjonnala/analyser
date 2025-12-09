from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import base64
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent
import io
from PIL import Image

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ.get('DB_NAME', 'test_database')]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Get Emergent LLM Key
EMERGENT_KEY = os.environ.get('EMERGENT_LLM_KEY', '')

# Models
class AnalysisResult(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    filename: str
    file_type: str
    analysis: str
    confidence_score: float
    is_deepfake: bool
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class AnalysisResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    analysis: str
    confidence_score: float
    is_deepfake: bool
    timestamp: str

# Routes
@api_router.get("/")
async def root():
    return {"message": "Deepfake Detection API is running"}

@api_router.post("/analyze", response_model=AnalysisResponse)
async def analyze_media(file: UploadFile = File(...)):
    try:
        # Validate file type
        allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/webp', 'video/mp4', 'video/mov']
        if file.content_type not in allowed_types:
            raise HTTPException(status_code=400, detail="Unsupported file type. Only JPEG, PNG, WEBP images and MP4, MOV videos allowed.")
        
        # Read file
        contents = await file.read()
        
        # Convert to base64
        file_base64 = base64.b64encode(contents).decode('utf-8')
        
        # Initialize LLM Chat
        chat = LlmChat(
            api_key=EMERGENT_KEY,
            session_id=str(uuid.uuid4()),
            system_message="You are an expert deepfake detection AI. Analyze media files to detect signs of manipulation, deepfakes, or synthetic content. Provide detailed analysis with confidence scores."
        ).with_model("openai", "gpt-5.1")
        
        # Create image content
        image_content = ImageContent(image_base64=file_base64)
        
        # Prepare analysis prompt
        analysis_prompt = """Analyze this media file for deepfake or manipulation detection. Provide:
        
1. **Authenticity Assessment**: Is this content real or manipulated/deepfake?
2. **Confidence Score**: Rate your confidence (0-100%)
3. **Key Indicators**: List specific signs you observed
4. **Technical Analysis**: Describe artifacts, inconsistencies, or anomalies
5. **Verdict**: REAL or DEEPFAKE

Format your response clearly with these sections."""
        
        # Send message with image
        user_message = UserMessage(
            text=analysis_prompt,
            file_contents=[image_content]
        )
        
        response = await chat.send_message(user_message)
        
        # Parse response to extract confidence and verdict
        analysis_text = response
        
        # Simple parsing logic
        is_deepfake = 'DEEPFAKE' in analysis_text.upper() and 'REAL' not in analysis_text.upper().split('VERDICT')[0] if 'VERDICT' in analysis_text.upper() else 'FAKE' in analysis_text.upper() or 'MANIPULATED' in analysis_text.upper()
        
        # Extract confidence score
        confidence = 75.0  # Default
        if '%' in analysis_text:
            try:
                import re
                matches = re.findall(r'(\d+)%', analysis_text)
                if matches:
                    confidence = float(matches[0])
            except:
                pass
        
        # Create result
        result = AnalysisResult(
            filename=file.filename,
            file_type=file.content_type,
            analysis=analysis_text,
            confidence_score=confidence,
            is_deepfake=is_deepfake
        )
        
        # Save to database
        doc = result.model_dump()
        doc['timestamp'] = doc['timestamp'].isoformat()
        await db.analyses.insert_one(doc)
        
        return AnalysisResponse(
            id=result.id,
            filename=result.filename,
            file_type=result.file_type,
            analysis=result.analysis,
            confidence_score=result.confidence_score,
            is_deepfake=result.is_deepfake,
            timestamp=result.timestamp.isoformat()
        )
        
    except Exception as e:
        logging.error(f"Analysis error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")

@api_router.get("/history", response_model=List[AnalysisResponse])
async def get_history():
    try:
        analyses = await db.analyses.find({}, {"_id": 0}).sort("timestamp", -1).limit(50).to_list(50)
        return analyses
    except Exception as e:
        logging.error(f"History retrieval error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve history: {str(e)}")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()