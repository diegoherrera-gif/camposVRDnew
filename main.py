from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from database import engine, Base
from api import routes

# Crear tablas en BD al inicio (para dev/demo)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Voice Bot Integration")

from fastapi.responses import FileResponse

app.mount("/static", StaticFiles(directory="static"), name="static")
app.include_router(routes.router)

@app.get("/")
async def read_index():
    return FileResponse('index.html')

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
