# PulseIQ Contract IQ -- Prototype

AV project delivery intelligence. Not a generic contract summarizer. Every
extracted item is traceable to a source document, page, and excerpt, and
nothing becomes a project fact until a human accepts it.

## Stack

- **Backend:** FastAPI + SQLAlchemy + SQLite. Extraction runs against an LLM
  provider you configure -- Ollama (local, free, default) or Anthropic API
  (paid, opt-in, better quality).
- **Frontend:** React + Vite, no UI framework dependency, dark industrial
  theme, IBM Plex Sans + JetBrains Mono.

## Running it

### Backend

```bash
cd backend
./run.sh
```

First run creates a venv, installs dependencies, and copies `.env.example`
to `.env`. Edit `.env` if you're not running Ollama on `localhost:11434`, or
to switch `LLM_PROVIDER` to `anthropic` and supply `ANTHROPIC_API_KEY`.

If you're using Ollama, pull a model first:

```bash
ollama serve
ollama pull llama3.1
```

The API comes up on `http://localhost:8000`. Interactive docs at
`http://localhost:8000/docs`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Comes up on `http://localhost:5173`, proxies `/api` to the backend.

## How it works

1. Create a project.
2. Upload a contract/spec (PDF, DOCX, or TXT). Nothing is invented -- the
   project starts empty and stays empty until you upload something.
3. Hit **Analyze** on the document. This runs it through 15 category-specific
   extraction passes (scope, obligations, responsibility, schedule,
   submittals, procurement, technical, dependencies, site readiness, testing
   & acceptance, training, closeout, warranty, standards, risk/exposure).
   Each finding carries the page it came from and a short source excerpt.
4. Review findings in the **Contract Analysis** workspace (source + findings
   side by side) or the **Requirement Register** (project-wide table).
   Accept, reject, flag for clarification, or promote to a
   Requirement/Risk/Issue/Dependency/Task/RFI.
5. Upload a second document from the same project and conflicting findings
   get flagged in **Conflicts** -- Contract IQ shows you both sides and
   requires a human to resolve it; it doesn't guess which document wins.
6. Ask the **AI Assistant** questions. It only answers from what's actually
   in your uploaded documents and says so plainly when something isn't
   covered.

## Notes on the extraction model

The 15 extraction categories are stored as one `Finding` table (see
`backend/app/models.py`) differentiated by `category`, rather than 15
separate tables. That's the Requirement Register, Obligation Log,
Responsibility Matrix, Risk Log, Submittal Log, and Dependency Log, all
filterable views over the same underlying rows. Keeps the schema sane while
still giving you every category the spec asked for.

## Known limitations (it's a prototype, not a final delivery)

- PDF text extraction uses `pypdf`; scanned/image-only PDFs will come back
  empty (no OCR pass).
- The AI Assistant's retrieval is keyword-overlap based, not vector
  embeddings -- deliberately, to avoid a paid embeddings API dependency. Works
  fine for a single project's document set; will degrade on very large
  document libraries.
- Conflict detection compares findings pairwise across documents per
  category; it's LLM-judged, so treat flagged conflicts as "review this,"
  not gospel.
- No auth. This is a local prototype, not something to expose on the open
  internet as-is.
