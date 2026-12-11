
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from groq import Groq
import os
from dotenv import load_dotenv
import base64
import fitz

load_dotenv()

app = FastAPI(title="AI Resume Analyzer")

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise RuntimeError("GROQ_API_KEY is missing. Check your .env file.")

client = Groq(api_key=api_key.strip())


@app.get("/")
def Home():
    return {"message": "Welcome to AI Resume Analyzer"}


@app.post("/analyzer")
def analyze_resume(resume: UploadFile = File(...), jd: str = Form(...)):

    allowed_types = [
        "image/png",
        "image/jpeg",
        "image/jpg",
        "application/pdf"
    ]

    if resume.content_type not in allowed_types:
        raise HTTPException(
            status_code=415,
            detail="Only PDF, PNG, JPG and JPEG files are allowed."
        )

    if not jd.strip():
        raise HTTPException(
            status_code=400,
            detail="Job description cannot be empty."
        )

    file_bytes = resume.file.read()

    if not file_bytes:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty."
        )

    image_urls = []

    if resume.content_type == "application/pdf":

        try:
            doc = fitz.open(stream=file_bytes, filetype="pdf")

            if doc.page_count == 0:
                raise HTTPException(
                    status_code=400,
                    detail="PDF contains no pages."
                )

            for page in doc:
                pix = page.get_pixmap(dpi=120)
                img_bytes = pix.tobytes("png")

                base64_image = base64.b64encode(
                    img_bytes
                ).decode("utf-8")

                image_urls.append(
                    f"data:image/png;base64,{base64_image}"
                )

            doc.close()

        except Exception as e:
            if isinstance(e, HTTPException):
                raise
            raise HTTPException(
                status_code=400,
                detail=f"Could not read PDF: {str(e)}"
            )

    else:

        base64_image = base64.b64encode(
            file_bytes
        ).decode("utf-8")

        image_urls.append(
            f"data:{resume.content_type};base64,{base64_image}"
        )

    content = [
        {
            "type": "text",
            "text": f"""
You are a professional AI Resume Analyzer and Recruitment Expert.

Analyze the uploaded resume strictly against the following Job Description.

JOB DESCRIPTION:
{jd}

Provide your analysis using these exact sections:

1. RESUME SUMMARY
Write a concise summary of the candidate's actual profile.

2. MATCHING SKILLS
Identify skills that appear in both the resume and job requirements.

3. MISSING SKILLS
Identify important job requirements that are not demonstrated
in the resume. Do not assume the candidate has these skills.

4. ATS KEYWORD ANALYSIS
Identify important keywords from the job description.
Mention which are found and which are missing in the resume.

5. EXPERIENCE ANALYSIS
Compare the candidate's documented experience with the
experience requirements in the job description.

6. EDUCATION ANALYSIS
Compare the candidate's documented education with the
job's educational requirements.

7. IMPROVEMENT SUGGESTIONS
Give practical suggestions to improve the resume for this job.

8. IMPROVED RESUME BULLET POINTS
Rewrite existing resume bullet points professionally.
Only use information and achievements actually present
in the resume. Never invent experience, numbers or results.

9. ATS READINESS REVIEW
Review formatting, readability, section structure and
whether important information is identifiable.
Do not claim guaranteed ATS compatibility.

10. OVERALL MATCH SCORE
Give a score out of 100 based on the demonstrated
alignment between the resume and job description.
Briefly explain the score.

STRICT RULES:
- Do not invent qualifications, skills or experience.
- Do not assume missing information.
- Be honest and critical.
- Distinguish missing evidence from confirmed lack of ability.
- Keep the analysis clear and organized.
- Base every conclusion on the uploaded resume and JD.
"""
        }
    ]

    for url in image_urls:
        content.append({
            "type": "image_url",
            "image_url": {"url": url}
        })

    try:

        completion = client.chat.completions.create(
            model="qwen/qwen3.8-27b",
            max_tokens=1800,
            messages=[
                {
                    "role": "user",
                    "content": content
                }
            ],
            temperature=0.3,
        )

        analysis = completion.choices[0].message.content

        return {
            "file name": resume.filename,
            "Output": analysis
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Groq API Error: {str(e)}"
        )
