
import streamlit as st
import requests
import re
import base64
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4


# ---------------- CONFIGURATION ----------------

API_URL = "http://127.0.0.1:8000/analyzer"

st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon="📄",
    layout="centered"
)


# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>
    .block-container {
        max-width: 850px;
        padding-top: 2.5rem;
    }

    .main-title {
        font-size: 36px;
        font-weight: 700;
        text-align: center;
    }

    .subtitle {
        text-align: center;
        color: #888888;
        margin-bottom: 30px;
    }

    div.stButton > button {
        width: 100%;
        height: 45px;
        font-weight: 600;
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)


# ---------------- HEADER ----------------

st.markdown(
    '<div class="main-title">AI Resume Analyzer</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">Analyze your resume against any job description.</div>',
    unsafe_allow_html=True
)

st.divider()


# ---------------- RESUME UPLOAD ----------------

st.subheader("1. Upload Your Resume")

resume = st.file_uploader(
    "Choose PDF or Image",
    type=["pdf", "png", "jpg", "jpeg"],
    help="Upload a PDF, PNG or JPEG resume."
)


# ---------------- RESUME PREVIEW ----------------

if resume is not None:

    st.success(f"Uploaded: {resume.name}")

    st.caption(
        f"File size: {resume.size / 1024:.2f} KB"
    )

    with st.expander("Preview Resume", expanded=False):

        if resume.type == "application/pdf":

            pdf_base64 = base64.b64encode(
                resume.getvalue()
            ).decode("utf-8")

            pdf_html = f"""
            <iframe
                src="data:application/pdf;base64,{pdf_base64}"
                width="100%"
                height="500"
                type="application/pdf">
            </iframe>
            """

            st.components.v1.html(
                pdf_html,
                height=510,
                scrolling=False
            )

        else:

            st.image(
                resume.getvalue(),
                use_container_width=True
            )


# ---------------- JOB DESCRIPTION ----------------

st.divider()

st.subheader("2. Job Description")

jd = st.text_area(
    "Paste or edit the job description",
    height=220,
    placeholder="Paste the complete job description here..."
)


# ---------------- ANALYZE BUTTON ----------------

st.divider()

analyze = st.button(
    "Analyze Resume",
    type="primary",
    use_container_width=True
)


# ---------------- API CONNECTION ----------------

if analyze:

    if resume is None:
        st.warning("Please upload your resume.")

    elif not jd.strip():
        st.warning("Please enter a job description.")

    else:

        with st.spinner("AI is analyzing your resume..."):

            try:

                files = {
                    "resume": (
                        resume.name,
                        resume.getvalue(),
                        resume.type
                    )
                }

                data = {
                    "jd": jd
                }

                response = requests.post(
                    API_URL,
                    files=files,
                    data=data,
                    timeout=300
                )

                if response.status_code == 200:

                    result = response.json()

                    st.session_state["analysis"] = result["Output"]
                    st.session_state["filename"] = result["file name"]

                    st.success("Resume analysis completed!")

                else:

                    try:
                        error = response.json().get(
                            "detail", response.text
                        )
                    except ValueError:
                        error = response.text

                    st.error(f"API Error: {error}")

            except requests.exceptions.ConnectionError:

                st.error(
                    "Cannot connect to FastAPI. "
                    "Make sure your backend is running."
                )

            except requests.exceptions.Timeout:

                st.error(
                    "Request timed out. Try a smaller PDF or fewer pages."
                )

            except Exception as e:

                st.error(f"Something went wrong: {str(e)}")


# ---------------- RESULTS ----------------

if "analysis" in st.session_state:

    analysis = st.session_state["analysis"]

    st.divider()

    st.subheader("3. Resume Analysis")

    st.caption(
        f"Analyzed file: {st.session_state['filename']}"
    )

    # Extract match score from LLM response

    score_match = re.search(
        r"(?:overall\s+)?match\s+score\s*[:\-]?\s*(\d{1,3})\s*(?:/|out of)\s*100",
        analysis,
        re.IGNORECASE
    )

    if score_match:

        score = min(int(score_match.group(1)), 100)

        st.metric(
            label="Overall Resume Match",
            value=f"{score}/100"
        )

        st.progress(score / 100)

    # Display complete LLM response

    with st.container(border=True):

        st.markdown(analysis)

    # ---------------- PDF REPORT ----------------

    def create_pdf_report(text, filename):

        buffer = BytesIO()

        pdf = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=45,
            leftMargin=45,
            topMargin=45,
            bottomMargin=45
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            fontSize=19,
            leading=25,
            textColor=colors.HexColor("#2457A7"),
            spaceAfter=18
        )

        body_style = ParagraphStyle(
            "ReportBody",
            parent=styles["BodyText"],
            fontSize=9,
            leading=14,
            spaceAfter=8
        )

        heading_style = ParagraphStyle(
            "ReportHeading",
            parent=styles["Heading2"],
            fontSize=12,
            leading=17,
            spaceBefore=10,
            spaceAfter=6,
            textColor=colors.HexColor("#2457A7")
        )

        story = []

        story.append(
            Paragraph("AI Resume Analysis Report", title_style)
        )

        story.append(
            Paragraph(
                f"Resume: {escape(filename)}",
                body_style
            )
        )

        story.append(Spacer(1, 12))

        for line in text.splitlines():

            line = line.strip()

            if not line:
                story.append(Spacer(1, 5))
                continue

            # Remove basic Markdown formatting

            clean_line = re.sub(r"\*\*(.*?)\*\*", r"\1", line)
            clean_line = clean_line.replace("**", "")
            clean_line = clean_line.replace("`", "")

            # Replace unsupported characters for standard PDF font

            clean_line = (
                clean_line.encode("latin-1", "replace")
                .decode("latin-1")
            )

            safe_line = escape(clean_line)

            if line.startswith("#"):
                story.append(
                    Paragraph(
                        safe_line.lstrip("# "),
                        heading_style
                    )
                )

            else:
                story.append(
                    Paragraph(safe_line, body_style)
                )

        pdf.build(story)

        buffer.seek(0)

        return buffer.getvalue()

    pdf_report = create_pdf_report(
        analysis,
        st.session_state["filename"]
    )

    st.download_button(
        label="Download Analysis Report (PDF)",
        data=pdf_report,
        file_name="Resume_Analysis_Report.pdf",
        mime="application/pdf",
        use_container_width=True
    )

    # ---------------- CLEAR RESULTS ----------------

    if st.button("Clear Results"):

        del st.session_state["analysis"]
        del st.session_state["filename"]

        st.rerun()
