# n8n Cloud + External Python API: Educational Summary & Infographic Agent

This package implements **Option A**:

```text
n8n Cloud = orchestrator
External Python API = heavy document processing
OpenAI API = text + visual generation
Google Drive / webhook response = delivery
```

The system can:

1. Receive example summary PDFs, infographic example PDFs, and a raw subject PDF.
2. Extract PDF text.
3. Analyze summary style.
4. Analyze infographic style.
5. Extract the raw subject structure.
6. Generate a student-helper summary booklet JSON.
7. Create a DOCX + PDF summary booklet.
8. Generate an infographic storyboard and image prompts.
9. Optionally generate infographic images and merge them into one PDF.
10. Return everything as one ZIP package to n8n.

---

## Folder contents

```text
app/                         FastAPI application
prompts/                     AI prompt templates
n8n/workflow_education_agent_single_endpoint.json
Dockerfile                   Deployable Docker image
render.yaml                  Optional Render deployment file
docker-compose.yml           Local Docker test
.env.example                 Environment variable template
```

---

## Step 1: Deploy the Python API

### Local test with Docker

```bash
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY and SERVICE_API_KEY

docker compose up --build
```

Test:

```bash
curl http://localhost:8000/health
```

Expected:

```json
{"status":"ok"}
```

### Deploy on Render

1. Create a GitHub repo.
2. Upload this folder.
3. In Render, create a new **Web Service** from the repo.
4. Use Docker environment.
5. Add environment variables:

```text
OPENAI_API_KEY=your OpenAI API key
OPENAI_TEXT_MODEL=gpt-4.1-mini
OPENAI_IMAGE_MODEL=gpt-image-1
SERVICE_API_KEY=any strong secret
OUTPUT_DIR=/tmp/education_agent_outputs
```

After deployment, your API URL will look like:

```text
https://your-service-name.onrender.com
```

---

## Step 2: Import the n8n workflow

In n8n Cloud:

1. Go to **Workflows**.
2. Click **Import from file**.
3. Import:

```text
n8n/workflow_education_agent_single_endpoint.json
```

4. Create n8n variables:

```text
PYTHON_API_BASE_URL=https://your-service-name.onrender.com
SERVICE_API_KEY=the same SERVICE_API_KEY from Render
```

5. Open the workflow and check the **HTTP - Run Python pipeline** node.
6. Save and activate the workflow.

---

## Step 3: Send files to the webhook

The webhook expects multipart form-data with these binary field names:

```text
raw_subject              required
summary_example_1         optional
summary_example_2         optional
infographic_example_1     optional
infographic_example_2     optional
```

Optional text fields:

```text
generate_images=true or false
max_infographic_slides=10
```

For first tests, use:

```text
generate_images=false
```

This will produce:

```text
summary_booklet.docx
summary_booklet.pdf
summary_style.json
visual_style.json
subject_structure.json
booklet.json
storyboard.json
infographic_prompts.json
```

After the text pipeline works, set:

```text
generate_images=true
max_infographic_slides=3
```

Then test with 3 slides first to reduce cost/time. Later increase to 10.

---

## API endpoints

### Health

```http
GET /health
```

### Extract PDF

```http
POST /extract-pdf
```

Form-data:

```text
file=<pdf>
render_images=false
```

### Create summary files from booklet JSON

```http
POST /create-summary-files
```

JSON:

```json
{
  "filename_prefix": "student_helper_summary",
  "booklet": {}
}
```

Returns ZIP.

### Merge images into one PDF

```http
POST /merge-images-to-pdf
```

Form-data:

```text
images=<png files>
filename=infographic_full.pdf
```

### Full pipeline

```http
POST /run-full-pipeline
```

Returns ZIP.

---

## Recommended workflow strategy

Start in this order:

1. Deploy API.
2. Test `/health`.
3. Import n8n workflow.
4. Run workflow with `generate_images=false`.
5. Check the DOCX/PDF output.
6. Run with `generate_images=true` and `max_infographic_slides=1`.
7. Increase slides gradually.

---

## Important notes

- The summary booklet is created with Arabic RTL formatting.
- The PDF conversion uses LibreOffice inside the Docker image.
- Infographic generation can be costly because every slide is an image generation request.
- Do not send confidential student data unless your deployment and OpenAI account are configured for your privacy requirements.
- Do not copy long textbook passages directly; the prompts instruct the model to summarize and rewrite.

---

## Troubleshooting

### PDF not created

Check ZIP for:

```text
PDF_CONVERSION_ERROR.txt
```

This usually means LibreOffice failed. Rebuild Docker image or check Render logs.

### n8n says binary field missing

Make sure uploaded file field names exactly match:

```text
raw_subject
summary_example_1
summary_example_2
infographic_example_1
infographic_example_2
```

### Workflow times out

Set `generate_images=false` for testing. Image generation can take longer.

### OpenAI JSON parse error

Run again with smaller raw PDFs or split large books into parts. Very large PDFs can exceed model limits.

