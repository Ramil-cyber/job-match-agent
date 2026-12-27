# Agentic AI Research & Career Assistant

An AI-powered assistance platform designed to support students,
researchers, faculty members, and professionals with career
development, data science, and academic research workflows.

The project emphasizes evidence-grounded AI assistance, structured
output validation, responsible AI practices, and human review.

## Live Application

https://ramil-job-match-demo.streamlit.app/

The public portfolio provides fictional demonstrations without
requiring sign-in or OpenAI API calls.

Optional live AI workflows require verified Google authentication,
persistent usage limits, safety screening, and server-side credentials.

## Platform Workspaces

### Career Assistance

| Tool | Status |
|---|---|
| Job Match Agent | Implemented |
| Resume Optimization | Implemented |
| Cover Letter Generator | Implemented |
| Interview Preparation | Implemented |
| Skill Gap Analysis | Implemented |
| Multi-Job Comparison | Planned |
| Application Tracker | Planned |

### Data Science Assistance

| Tool | Status |
|---|---|
| Python and R Coding Assistant | Planned |
| Data Quality Analysis | Planned |
| Statistical Analysis | Planned |
| Machine Learning Advisor | Planned |
| Data Visualization Assistant | Planned |

### Research Assistance

| Tool | Status |
|---|---|
| Research Literature Assistant | Planned |
| Research Methodology Assistant | Planned |
| Document Comparison | Planned |

Implemented tools provide fictional demonstrations and protected
live workflows when the required configuration is enabled.

### Platform Progress

- Career Assistance: 5 of 7 tools implemented.
- Data Science Assistance: 0 of 5 tools implemented.
- Research Assistance: 0 of 3 tools implemented.
- Overall platform: 5 of 15 tools implemented.

## Implemented Career Assistance Tools

### 1. Job Match Agent

- Compares resume evidence against job requirements.
- Distinguishes required and preferred qualifications.
- Identifies missing or weak qualifications.
- Suggests truthful resume improvements.
- Generates five likely interview questions.
- Validates the completed report.
- Supports PDF and Markdown exports.

### 2. Resume Optimization

- Reviews professional resume content.
- Supports general or job-specific optimization.
- Identifies strengths and areas for improvement.
- Suggests evidence-grounded bullet rewrites.
- Filters insignificant or unchanged rewrites.
- Protects documented numerical achievements.
- Identifies relevant qualification gaps.
- Provides clarification questions.
- Uses Pydantic structured output validation.
- Supports PDF and Markdown exports.

### 3. Cover Letter Generator

- Generates personalized cover letter drafts.
- Connects documented experience with target job requirements.
- Supports professional, confident, and concise writing tones.
- Uses structured Pydantic output validation.
- Associates paragraphs with supporting resume excerpts.
- Applies checks for unsupported numerical claims.
- Provides separate review notes.
- Supports PDF, Word (DOCX), and Markdown exports.
- Targets a concise, one-page professional letter.
- Adds the applicant's name locally without another AI request.
- Provides a fictional demonstration without API usage.

### 4. Interview Preparation Assistant

- Generates six personalized interview questions.
- Includes two technical, two behavioral, one HR,
  and one skill-gap clarification question.
- Provides concise, interview-ready suggested answers.
- Distinguishes experience-based, conceptual,
  and clarification-based answers.
- Provides STAR frameworks when sufficiently supported
  by the submitted resume.
- Helps users prepare truthful professional and academic examples.
- Validates supporting resume excerpts and numerical claims
  in experience-based answers.
- Rejects duplicate questions and invalid category distributions.
- Provides explanations of why interviewers may ask questions.
- Generates individual preparation tips and overall recommendations.
- Supports professional multipage PDF, Word (DOCX),
  and Markdown exports.
- Includes a manually authored fictional demonstration
  with seven offline quality checks.
- Uses protected authentication and shared persistent usage limits.

### 5. Skill Gap Analysis

- Compares documented resume skills with the requirements
  of a target job description.
- Distinguishes required and preferred skills.
- Classifies skills as demonstrated, partially demonstrated,
  or not documented.
- Provides supporting excerpts from the resume and
  job description.
- Separates missing documentation from confirmed lack of ability.
- Derives high, medium, and maintenance development priorities.
- Displays descriptive skill assessment and priority counts.
- Generates a personalized 90-day professional development roadmap.
- Organizes learning activities into 30-, 60-, and 90-day milestones.
- Provides learning objectives and practical development activities.
- Associates each activity with relevant assessed skills.
- Provides measurable completion criteria.
- Generates clarification questions about existing experience.
- Validates source evidence, duplicate skills, priority coverage,
  roadmap sequencing, and references to assessed skills.
- Avoids artificial ATS scores and employment probability estimates.
- Supports professional multipage PDF, editable Word (DOCX),
  and Markdown exports.
- Includes a manually authored fictional scenario with seven
  offline quality checks.
- Uses verified authentication, safety screening, and shared
  persistent usage limits.

## Documentation

- [Platform Architecture](docs/PLATFORM_ARCHITECTURE.md)
- [Technical Guide — Markdown](docs/TECHNICAL_GUIDE.md)
- [Technical Guide — PDF](docs/Job_Match_Agent_Technical_Guide.pdf)
- [Protected Public Deployment Guide](docs/PUBLIC_DEPLOYMENT.md)
- [Job Match Quality Benchmark](docs/BENCHMARK.md)

The original technical guides describe the foundational Job Match
Agent. The platform architecture and deployment documentation cover
the expanded application.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| OpenAI API | AI-powered reasoning and generation |
| OpenAI Agents SDK | Job Match Agent execution |
| Pydantic | Structured output validation |
| Streamlit | Interactive web interface |
| Supabase / PostgreSQL | Persistent usage limits |
| Google OpenID Connect | Verified user authentication |
| ReportLab | PDF generation |
| python-docx | Word generation and extraction |
| pypdf | PDF text extraction |
| pytest | Automated testing |
| Git and GitHub | Version control and development workflow |

## Application Architecture

The protected public workflow follows these steps:

1. Select an implemented assistance tool.
2. Verify feature configuration and user authentication.
3. Check available persistent usage limits.
4. Paste text or upload supported documents.
5. Validate inputs and require privacy confirmation.
6. Reserve one shared quota attempt atomically.
7. Perform OpenAI safety screening.
8. Run a constrained AI generation request.
9. Validate the generated output.
10. Display the result for human review.
11. Generate downloadable documents.

Saved fictional examples bypass the live AI workflow and require
no paid API requests.

Each career tool maintains separate report-generation and presentation
logic while sharing common authentication, document input,
configuration, and quota infrastructure.

## Responsible AI and Guardrails

The application is designed to:

- Use information supported by submitted source documents.
- Avoid inventing qualifications, experience, or achievements.
- Identify unsupported requirements separately.
- Distinguish demonstrated experience from conceptual knowledge.
- Avoid inventing missing behavioral interview details.
- Distinguish undocumented skills from confirmed lack of ability.
- Derive skill development priorities from documented
  qualification requirements.
- Avoid unsupported ATS scores and hiring probability estimates.
- Treat submitted documents as data rather than instructions.
- Reject incomplete or incorrectly structured AI output.
- Require human review of generated content.
- Require verified authentication for public live workflows.
- Enforce persistent per-account, daily, and overall usage limits.
- Stop safely when required configuration or quota storage fails.
- Process uploaded documents in memory.
- Constrain input length and generation output.
- Perform safety screening before AI generation.
- Keep credentials outside Git and browser-visible content.
- Avoid storing submitted documents in the quota database.

Structured validation and evidence checks reduce risk but do not
guarantee that every generated statement is factually correct.

Conceptual interview answers require independent technical review.
Clarification-based answers must be personalized using the
candidate's actual knowledge and experience.

Skill development roadmaps provide suggested learning activities,
not guaranteed outcomes, professional certifications,
or employment qualifications.

The application is an educational and professional assistance tool,
not an automated hiring decision system.

## Interface Design

The platform uses a shared responsive Streamlit design system with
deep navy surfaces, teal accents, reusable hero sections, workflow
cards, form panels, status metrics, and report containers.

The public portfolio provides three main workspaces:

- Career Assistance
- Data Science Assistance
- Research Assistance

Visual theme tokens are maintained in `.streamlit/config.toml`.

Reusable UI components are maintained in
`job_match_agent/streamlit_ui.py`.

## Project Structure

```text
job-match-agent/
├── portfolio_app.py
├── web_app.py
├── app.py
├── job_match_agent/
│   ├── agent_core.py
│   ├── agent_tools.py
│   ├── platform_catalog.py
│   ├── platform_ui.py
│   ├── public_analysis.py
│   ├── public_openai.py
│   ├── resume_optimization.py
│   ├── resume_openai.py
│   ├── resume_ui.py
│   ├── resume_demo.py
│   ├── resume_exports.py
│   ├── cover_letter.py
│   ├── cover_letter_openai.py
│   ├── cover_letter_ui.py
│   ├── cover_letter_demo.py
│   ├── cover_letter_exports.py
│   ├── interview_preparation.py
│   ├── interview_openai.py
│   ├── interview_ui.py
│   ├── interview_demo.py
│   ├── interview_exports.py
│   ├── skill_gap.py
│   ├── skill_gap_openai.py
│   ├── skill_gap_ui.py
│   ├── skill_gap_demo.py
│   ├── skill_gap_exports.py
│   ├── document_extraction.py
│   ├── report_validation.py
│   ├── quality_benchmark.py
│   ├── pdf_utils.py
│   ├── streamlit_inputs.py
│   └── streamlit_ui.py
├── database/
│   └── quota_schema.sql
├── docs/
├── examples/
├── tests/
├── assets/
├── .streamlit/
├── .env.example
└── requirements.txt
```

The structure above highlights the principal application modules.

## Installation

Clone the repository:

```bash
git clone https://github.com/Ramil-cyber/job-match-agent.git
cd job-match-agent
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the application and test dependencies:

```bash
python -m pip install -r requirements.txt
python -m pip install pytest
```

## Run the Public Portfolio

```bash
python -m streamlit run portfolio_app.py
```

Open:

http://localhost:8501

Select Career Assistance and explore one of the five implemented
tools.

Fictional demonstrations require no sign-in or OpenAI API calls.

## Configure Protected Live Features

The master public OpenAI feature must be enabled before any public
live AI workflow can operate.

The additional tools also require their respective feature flags.

```text
ENABLE_PUBLIC_OPENAI_ANALYSIS=false
ENABLE_PUBLIC_RESUME_OPTIMIZATION=false
ENABLE_PUBLIC_COVER_LETTER_GENERATION=false
ENABLE_PUBLIC_INTERVIEW_PREPARATION=false
ENABLE_PUBLIC_SKILL_GAP_ANALYSIS=false
```

Keep these settings disabled during initial setup and offline testing.

Live features require:

- A valid OpenAI API key.
- Google OpenID Connect configuration.
- A dedicated Supabase quota database.
- A private user-identifier hashing secret.
- Appropriate usage limits.
- Successful authentication and quota checks.

See the [deployment guide](docs/PUBLIC_DEPLOYMENT.md)
for configuration and rollout instructions.

## Shared Public Usage Limits

| Limit | Default |
|---|---:|
| Attempts per verified account | 3 |
| Shared daily attempts | 10 |
| Overall demonstration attempts | 100 |
| Maximum resume characters | 10,000 |
| Maximum job-description characters | 10,000 |
| Maximum upload size | 5 MB per document |
| General maximum output tokens | 3,000 |
| Resume optimization output cap | 2,500 tokens |
| Cover letter generation output cap | 2,500 tokens |
| Interview preparation output cap | 3,000 tokens |
| Skill gap analysis output cap | 3,000 tokens |

Job Match Agent, Resume Optimization, Cover Letter Generator,
Interview Preparation, and Skill Gap Analysis share the same
persistent usage allowance.

One submitted workflow reserves one attempt before any OpenAI
request.

Reserved attempts remain counted if subsequent processing fails.
Downloading reports, viewing fictional examples, or editing a cover
letter's local applicant-name field does not consume an AI attempt.

Application quotas reduce spending risk but do not represent
an exact monetary spending guarantee.

## Run the Private OpenAI App

For a new local installation, create an ignored environment file:

```bash
cp .env.example .env
```

Add your API key privately.

Never overwrite an existing configured environment file or commit
real credentials.

Start the private Job Match application:

```bash
python -m streamlit run web_app.py
```

The private app remains separate from the public portfolio.

## Run the Command-Line Application

```bash
python app.py --resume examples/sample_resume.txt --job-description examples/sample_job_description.txt
```

The completed report is saved to:

```text
outputs/job_match_report.md
```

Validate the saved report:

```bash
python -m job_match_agent.quality_check
```

## Quality Evaluation

The Job Match benchmark compares a fictional saved OpenAI report
against eight human-labeled expected qualification assessments.

```bash
python -m job_match_agent.quality_benchmark
```

The saved example matched eight of eight expected labels with
zero false-positive qualification claims and zero missed demonstrated
matches.

Resume Optimization, Cover Letter Generator, Interview Preparation,
and Skill Gap Analysis include manually authored fictional examples
and offline quality checks.

### Interview Preparation Evaluation

The Interview Preparation demonstration checks:

- Report structure and supporting resume evidence.
- Required interview category distribution.
- Representation of documented dashboard experience.
- Preservation of a documented numerical achievement.
- Consistency of the STAR framework with expected evidence.
- Inclusion of a conceptual technical answer.
- Honest treatment of an undocumented cloud qualification.

### Skill Gap Analysis Evaluation

The Skill Gap Analysis demonstration evaluates one fictional
professional profile against a target position.

The example illustrates:

- Demonstrated Python experience.
- Partially demonstrated advanced SQL experience.
- Undocumented AWS experience.
- Undocumented model deployment experience.
- Required and preferred qualification distinctions.
- Evidence-grounded development priorities.
- A structured 90-day roadmap with practical learning activities
  and completion criteria.

The demonstration includes seven offline quality checks and
requires no OpenAI API calls.

These evaluations demonstrate selected workflow behavior and do
not establish general model accuracy.

## Automated Testing

Run the complete test suite:

```bash
python -m pytest -q
```

Phase 10 integration milestone:

```text
469 passed
```

Automated coverage includes:

- Job Match report validation.
- Document extraction and document safety checks.
- Authentication and quota enforcement.
- Safety screening and constrained generation.
- Pydantic schema validation.
- Resume evidence and rewrite validation.
- Cover letter evidence and numerical-claim validation.
- Interview category distribution and duplicate-question validation.
- Experience-based, conceptual, and clarification answer modes.
- STAR framework and supporting evidence validation.
- Skill classification and supporting source evidence.
- Duplicate skill and requirement validation.
- Deterministic development priority classification.
- Roadmap milestone sequencing and skill coverage.
- Learning activity references and completion criteria.
- PDF, Word, and Markdown exports.
- Fictional demonstration evaluation.
- Workspace navigation and feature controls.
- Protected user-interface workflows.
- Application-level integration tests.

Live OpenAI calls are mocked in the relevant automated tests.

## Privacy and Cost

Public live workflows ask users to submit fictional or carefully
redacted information.

Submitted document text is sent to OpenAI when a live workflow
is executed.

Source files are processed in memory. Generated public reports
remain in the active session and are not saved to shared files
or the quota database.

The quota database stores pseudonymous account identifiers,
attempt counters, and timestamps.

Real API keys, authentication credentials, and database secrets
must never be committed to Git.

## Current Limitations

- AI-generated recommendations, letters, interview answers,
  and development roadmaps require human verification.
- Evidence excerpt validation does not guarantee semantic accuracy.
- Conceptual answers may contain incorrect technical explanations.
- Complete STAR frameworks depend on sufficiently detailed
  resume evidence.
- Missing resume evidence does not prove a candidate lacks a skill.
- Suggested learning timelines may require adjustment according
  to individual experience, availability, and resources.
- Development recommendations do not guarantee employment,
  certification, or proficiency.
- Public live workflows depend on external service availability.
- Free-tier hosting and database resources have operational limits.
- Supported uploads include readable PDF, DOCX, and UTF-8 TXT.
- Image-only and scanned documents require separate OCR processing.
- PDF exports have font and page-size constraints.
- Word cover letter exports target one page,
  but pagination may vary by editor.
- The current fictional evaluations cover a limited number of scenarios.

## Future Development

### Career Assistance

- Multi-Job Comparison
- Application Tracker

### Data Science Assistance

- Python and R Coding Assistant
- Data Quality Analysis
- Statistical Analysis
- Machine Learning Advisor
- Data Visualization Assistant

### Research Assistance

- Research Literature Assistant
- Research Methodology Assistant
- Document Comparison

### Potential Technical Extensions

- Retrieval-Augmented Generation (RAG)
- LangGraph orchestration
- LangSmith evaluation and tracing
- FastAPI backend services
- Docker-based deployment

Future integrations will be evaluated for usefulness, privacy,
reproducibility, and cost before implementation.