# Resume Analyzer FastAPI 
 
FastAPI-based Resume Analyzer using OCR and Groq LLM API, containerized with Docker. 
 
## Run with Docker 
```bash 
docker build -t resume-analysis . 
docker run -p 8000:8000 --env-file .env resume-analysis 
``` 
 
Open http://127.0.0.1:8000/docs to test `/analyzer`. 
