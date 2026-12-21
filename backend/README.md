# Wardly — AI-Powered Wardrobe Management & Outfit Suggestion API

Wardly is a **FastAPI** backend that lets users upload photos of their clothing items, automatically analyzes them using computer vision and AI, stores them in a searchable digital wardrobe, and generates outfit suggestions based on natural-language queries.

---

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
  - [Prerequisites](#prerequisites)
  - [Installation](#installation)
  - [Environment Variables](#environment-variables)
  - [Running the Server](#running-the-server)
- [API Reference](#api-reference)
  - [Upload a Wardrobe Item](#1-upload-a-wardrobe-item)
  - [List All Items](#2-list-all-items)
  - [Get Outfit Suggestions](#3-get-outfit-suggestions)
- [Pipeline Deep Dive](#pipeline-deep-dive)
  - [Upload Pipeline](#upload-pipeline)
  - [Recommendation Pipeline](#recommendation-pipeline)
- [Data Model](#data-model)
- [MongoDB Atlas Vector Search Setup](#mongodb-atlas-vector-search-setup)
- [Services Overview](#services-overview)
- [Error Handling](#error-handling)
- [Development](#development)

---

## Architecture Overview

```
┌─────────────┐     ┌─────────────────────────────────────────────────────┐
│   Client    │     │                   FastAPI Backend                   │
│ (Web/Mobile)│────▶│                                                     │
└─────────────┘     │  ┌──────────┐  ┌─────────────┐  ┌───────────────┐   │
                    │  │  Routes  │──│  Pipelines  │──│   Services    │   │
                    │  │ (api/)   │  │ (pipelines/)│  │  (services/)  │   │
                    │  └──────────┘  └─────────────┘  └──────┬────────┘   │
                    │                                        │            │
                    └────────────────────────────────────────┼────────────┘
                                                             │
                    ┌──────────────┐  ┌───────────┐  ┌───────▼───────┐
                    │   MongoDB    │  │ Cloudinary│  │ OpenRouter &  │
                    │ Atlas (Vector│  │(Image CDN)│  │ Groq (Vision) │
                    │   Search)    │  └───────────┘  └───────────────┘
                    └──────────────┘
```

The system is composed of four main layers:

1. **API Layer** (`app/api/`) — FastAPI route handlers for item upload, interactive job input, listing, auth, dashboard, and AI agent chat.
2. **Worker & Pipeline Layer** (`workers/`, `app/pipelines/`) — Redis-backed async worker and two-stage upload & recommendation orchestration.
3. **Service Layer** (`app/services/`) — AI/ML model wrappers (OpenRouter, Groq, FashionCLIP, Qwen embeddings, SegFormer, rembg) and key management.
4. **Config Layer** (`app/config/`) — MongoDB (Beanie), Redis, and Cloudinary client initialization.

---

## Features

### 📸 Two-Stage Smart Image Upload

- **Stage 1: Preprocessing (OpenRouter)** — Evaluates garment presence, detects wear category and sub-type with confidence scores, extracts a bounding box, and crops the garment before uploading to Cloudinary.
- **Interactive Clarification (`WAITING_FOR_USER`)** — If the image is ambiguous or confidence is below `0.75`, the pipeline pauses and generates structured questions for the user to answer via `POST /api/item/user-input` before resuming.
- **Stage 2: Deep Analysis (Groq)** — Runs category-specific structured vision analysis on the cropped garment image.

### 🧠 AI-Powered Analysis & Embeddings

- **FashionCLIP Embeddings** — Each item gets a 512-dimensional visual vector embedding for similarity search.
- **Qwen Text Embeddings** — Generates text embeddings (`qwen_embeddings.py`) for semantic wardrobe search.
- **Groq Vision Analysis** — Extracts detailed attributes (dominant colors, category, subcategory, fit, pattern, fabric, texture, closure, category-specific metadata) with per-attribute confidence scores and key rotation (`key_manager.py`).

### 🔍 Vector Search

- **MongoDB Atlas Vector Search** — Items are searchable by visual similarity using cosine similarity on FashionCLIP embeddings.
- **Text-to-Image Search** — Natural language queries are embedded with the same FashionCLIP text encoder, enabling cross-modal search.

### 👔 AI Outfit Suggestions

- **Context-Aware Styling** — Describe an occasion (e.g., "I want to go to a party") and the AI agent/pipeline generates complete outfit combinations from your wardrobe.
- **Color Coordination** — Considers color harmony and style compatibility.
- **Defensive Validation** — Verifies the model only references items that actually exist in the shortlist.

### 🗂️ Rich Data Model

- **16 Wardrobe Categories** — Topwear, Bottomwear, Dresswear, Drapewear, Outerwear, Innerwear, Footwear, Hosiery, Headwear, Eyewear, Earwear, Neckwear, Wristwear, Anklewear, Bags, Waistwear.
- **Category-Specific Metadata** — Each category has its own structured metadata (e.g., heel height for footwear, frame shape for eyewear).
- **Pydantic Discriminated Union** — Type-safe validation at runtime.

---

## Tech Stack

| Category          | Technology                                                         |
| ----------------- | ------------------------------------------------------------------ |
| **Framework**     | FastAPI, Uvicorn, Beanie (ODM)                                     |
| **Language**      | Python 3.12+                                                       |
| **Database & Queue** | MongoDB (with Atlas Vector Search index), Redis                 |
| **AI / ML**       | OpenRouter, Groq Vision, FashionCLIP (Marqo), Qwen3-Embedding, SegFormer B2 Clothes |
| **Image Proc.**   | rembg, Pillow, NumPy, PyTorch                                      |
| **Image Hosting** | Cloudinary                                                         |
| **Package Mgr**   | uv (Python package manager)                                        |
| **Validation**    | Pydantic v2                                                        |

---

## Project Structure

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app entry point, lifespan, CORS, static mount
│   ├── exceptions.py              # Custom exception classes
│   ├── agent/                     # Conversational styling agent & outfit tools
│   ├── api/
│   │   ├── items.py               # /api/item/upload, /user-input, /all, /pending
│   │   ├── suggestions.py         # POST /api/suggestions/
│   │   ├── agent.py               # /api/chat & /api/conversations
│   │   ├── auth.py                # Google OAuth & current user endpoints
│   │   └── dashboard.py           # /api/dashboard/overview
│   ├── config/
│   │   ├── cloudinary_client.py   # Cloudinary upload & thumbnail generation
│   │   ├── mongo_client.py        # MongoDB & Beanie initialization
│   │   └── redis_client.py        # Async Redis client & health check
│   ├── constants/
│   │   └── redis_keys.py          # Queue keys (PREPROCESSING_QUEUE_KEY)
│   ├── db/                        # Beanie DB helpers (items, users, api_keys, token_usage)
│   ├── models/
│   │   ├── image_upload_job.py    # Two-stage job state (JobStage, JobStatus)
│   │   ├── llm/                   # Structured LLM schemas (preprocessing, analysis)
│   │   └── wardrobe_schema.py     # Full wardrobe item discriminated union
│   ├── pipelines/
│   │   ├── upload_pipeline.py     # Stage 1 preprocessing & Stage 2 analysis
│   │   └── recommendation.py      # Query → vector search → outfit styling
│   ├── prompts/                   # Preprocessing, analysis, and recommendation prompts
│   ├── services/
│   │   ├── fashion_clip.py        # FashionCLIP embedding (image & text)
│   │   ├── groq_client.py         # Groq vision analysis client
│   │   ├── key_manager.py         # API key rotation & usage tracking
│   │   ├── openrouter_client.py   # OpenRouter preprocessing client
│   │   ├── qwen_embeddings.py     # Qwen text embedding service
│   │   ├── rembg_service.py       # Background removal for product shots
│   │   └── segformer.py           # Human parsing for on-model photos
│   └── static/                    # Demo HTML pages (index, items, outfits, dashboard)
├── workers/
│   └── image_processing_worker.py # Redis queue consumer for upload jobs
├── tests/                         # Pytest test suite
├── .env.example                   # Environment variable template
├── .gitignore
├── .python-version
├── pyproject.toml                 # Project metadata & dependencies
└── uv.lock                        # Locked dependency versions
```

---

## Getting Started

### Prerequisites

- **Python 3.12+**
- **uv** (Python package manager) — install with:
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
- **MongoDB Atlas** cluster with Vector Search enabled
- **Redis** instance (for job queuing)
- **Cloudinary** account
- **OpenRouter API** key & **Groq API** key(s)

### Installation

```bash
# Clone the repository
git clone https://github.com/Yashwant937363/Wardly.git
cd Wardly/backend

# Create environment file
cp .env.example .env

# Install dependencies
uv sync
```

### Environment Variables

Edit `.env` with your credentials:

```env
OPENROUTER_API_KEY=your_openrouter_api_key
GROQ_API_KEYS=your_groq_api_key_1,your_groq_api_key_2
CLOUDINARY_CLOUD_NAME=your_cloud_name
CLOUDINARY_API_KEY=your_cloudinary_api_key
CLOUDINARY_API_SECRET=your_cloudinary_api_secret
MONGODB_URI=your_mongodb_atlas_connection_string
MONGODB_DB=wardly
REDIS_URL=redis://localhost:6379
AUTH_GOOGLE_ID=your_google_client_id
AUTH_GOOGLE_SECRET=your_google_client_secret
HF_TOKEN=your_huggingface_token
```

### Running the Server & Worker

```bash
# Start the FastAPI server
uv run --env-file .env uvicorn app.main:app --reload

# Start the background image processing worker (in a separate terminal)
uv run --env-file .env -m workers.image_processing_worker
```

The server starts at `http://localhost:8000`. Static demo pages are available at:

- `http://localhost:8000/` — Upload an item
- `http://localhost:8000/items.html` — View wardrobe items
- `http://localhost:8000/outfits.html` — Get outfit suggestions

---

## API Reference

### 1. Upload a Wardrobe Item

```http
POST /api/items
```

Upload a clothing photo. The system automatically classifies the image type, segments the garment, analyzes attributes, generates an embedding, and stores everything in MongoDB.

**Request** (multipart/form-data):

| Field      | Type   | Required | Default    | Description               |
| ---------- | ------ | -------- | ---------- | ------------------------- |
| `file`     | File   | Yes      | —          | Clothing image (JPEG/PNG) |
| `owner_id` | String | No       | `user_123` | Owner identifier          |

**Response** `201 Created`:

```json
{
  "owner_id": "user_123",
  "vision_metadata": {
    "colors": {
      "dominant": [
        {"name": "Navy Blue", "rgb": [28, 45, 92], "hsv": [220, 70, 36], "hex": "#1C2D5C", "percentage": 85}
      ],
      "primary_color_family": "Blue",
      "secondary_color_family": "White"
    },
    "detected_attributes": {
      "category": "Shirt",
      "subcategory": "Casual Shirt",
      "fit": "Regular Fit",
      "sleeve_length": "Full Sleeve",
      "neck_style": "Button Down",
      "pattern": "Solid",
      "fabric": "Cotton",
      "texture": "Smooth",
      "closure": "Buttons",
      "logo_present": false,
      "graphic_present": false,
      "hood": false,
      "pockets": 2
    },
    "confidence": {
      "category": 0.98,
      "color": 0.95,
      "fabric": 0.88,
      "pattern": 0.99,
      "fit": 0.85
    },
    "image": {
      "original_url": "https://res.cloudinary.com/.../original.jpg",
      "thumbnail_url": "https://res.cloudinary.com/.../w_300/thumbnail.jpg",
      "segmented_url": "https://res.cloudinary.com/.../cutout.png"
    },
    "segmentation": {
      "mask_url": "https://res.cloudinary.com/.../mask.png",
      "bounding_box": [120, 45, 380, 520]
    },
    "embedding": [0.012, -0.034, ...]
  }
}
```

**Error Responses**:
| Status | Description |
|--------|--------------------------------------------------|
| 422 | Image is unusable (blurry, no garment visible) |
| 400 | Unsupported garment category |
| 503 | AI service temporarily unavailable |

### 2. List All Items

```http
GET /api/items
```

Returns all wardrobe items for all users.

**Response** `200 OK`:

```json
[
  {
    "_id": "665a1b2c3d4e5f6a7b8c9d0e",
    "owner_id": "user_123",
    "vision_metadata": { ... }
  }
]
```

### 3. Get Outfit Suggestions

```http
POST /api/outfit-suggestions/
```

Generate outfit combinations based on a natural-language query.

**Request**:

```json
{
  "query": "I want to go to a party",
  "owner_id": "user_123"
}
```

**Response** `200 OK`:

```json
{
  "combinations": [
    {
      "title": "Party-Ready Chic",
      "items": [
        {
          "item_id": "665a1b2c3d4e5f6a7b8c9d0e",
          "category": "Topwear",
          "reason": "Black sequined top matches the party vibe",
          "image_url": "https://res.cloudinary.com/.../thumb.jpg"
        },
        {
          "item_id": "665a1b2c3d4e5f6a7b8c9d0f",
          "category": "Bottomwear",
          "reason": "High-waisted jeans balance the sparkly top",
          "image_url": "https://res.cloudinary.com/.../thumb.jpg"
        }
      ],
      "styling_notes": "Add statement earrings and heeled boots to complete the look."
    }
  ]
}
```

**Error Responses**:
| Status | Description |
|--------|--------------------------------------------------|
| 404 | No wardrobe items found for this user |
| 502 | AI model referenced an item not in the shortlist |
| 503 | Styling service temporarily unavailable |

---

## Pipeline Deep Dive

### Upload Pipeline

The upload pipeline (`app/pipelines/upload_pipeline.py`) processes images asynchronously in two stages via `workers/image_processing_worker.py`:

```
POST /api/item/upload → Cloudinary + ImageUploadJob (PREPROCESSING, QUEUED) → Redis Queue
    │
    ▼
┌────────────────────────────────────────────────────────┐
│ Stage 1: Preprocessing (OpenRouter)                    │
│  - Evaluates garment presence, category, sub-type,     │
│    confidence scores, and bounding box                 │
│  - Low confidence / ambiguity → WAITING_FOR_USER       │
│    (user answers via POST /api/item/user-input)        │
│  - High confidence → crop & upload to Cloudinary,      │
│    advance to ANALYSING (QUEUED)                       │
└───────────────────────────┬────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────┐
│ Stage 2: Deep Analysis & Embeddings                    │
│  - Groq Vision: category-specific attributes & colors  │
│  - FashionCLIP: 512-dim image embedding                │
│  - Qwen3: text embedding                               │
└───────────────────────────┬────────────────────────────┘
                            │
                            ▼
┌────────────────────────────────────────────────────────┐
│ Build WardrobeItemDocument & Save to MongoDB           │
└────────────────────────────────────────────────────────┘
```

### Recommendation Pipeline

The recommendation pipeline (`app/pipelines/recommendation.py`) generates outfit suggestions:

```
User Query (e.g., "I want to go to a party")
    │
    ▼
┌─────────────────────────────────────┐
│ 1. Text Embedding (FashionCLIP)     │
│    - Encodes query into 512-dim     │
│      vector in the same space as    │
│      stored image embeddings        │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 2. MongoDB Atlas $vectorSearch      │
│    - Cosine similarity search       │
│    - Filtered by owner_id           │
│    - Returns top 15 candidate items │
│    - Includes thumbnail URLs        │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 3. LLM Outfit Generation             │
│    - Receives shortlisted items     │
│    - Builds 1-2 outfit combos       │
│    - Considers:                     │
│      • Occasion/style match         │
│      • Color coordination           │
│      • Category completeness        │
│    - Returns structured JSON        │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ 4. Defensive Validation             │
│    - Verifies all item_ids exist    │
│      in the shortlist               │
│    - Fetches missing thumbnail URLs │
│    - Raises ValueError if the LLM   │
│      hallucinated items             │
└──────────────┬──────────────────────┘
               │
               ▼
         Return OutfitSuggestions
```

---

## Data Model

### Wardrobe Item (MongoDB Document)

```json
{
  "_id": ObjectId("..."),
  "owner_id": "user_123",
  "vision_metadata": {
    "colors": {
      "dominant": [
        {
          "name": "Navy Blue",
          "rgb": [28, 45, 92],
          "hsv": [220, 70, 36],
          "hex": "#1C2D5C",
          "percentage": 85
        }
      ],
      "primary_color_family": "Blue",
      "secondary_color_family": "White"
    },
    "detected_attributes": {
      "category": "Shirt",
      "subcategory": "Casual Shirt",
      "fit": "Regular Fit",
      "sleeve_length": "Full Sleeve",
      "neck_style": "Button Down",
      "pattern": "Solid",
      "fabric": "Cotton",
      "texture": "Smooth",
      "closure": "Buttons",
      "neckline": null,
      "logo_present": false,
      "graphic_present": false,
      "hood": false,
      "pockets": 2
    },
    "confidence": {
      "category": 0.98,
      "color": 0.95,
      "fabric": 0.88,
      "pattern": 0.99,
      "fit": 0.85
    },
    "image": {
      "original_url": "https://...",
      "thumbnail_url": "https://...",
      "segmented_url": "https://..."
    },
    "segmentation": {
      "mask_url": "https://...",
      "bounding_box": [120, 45, 380, 520]
    },
    "embedding": [0.012, -0.034, ...]
  }
}
```

### Category-Specific Schema (Pydantic Discriminated Union)

The `wardrobe_schema.py` defines a discriminated union with 16 categories, each with its own metadata shape:

| Category   | Metadata Fields                                   |
| ---------- | ------------------------------------------------- |
| Topwear    | sleeveType, neckline, fit, pattern, length        |
| Bottomwear | fit, length, waistRise, closure                   |
| Dresswear  | length, neckline, sleeveType, fit                 |
| Drapewear  | drapeType, blouseIncluded, workType, fabricWeight |
| Outerwear  | closureType, warmthLevel                          |
| Innerwear  | (none)                                            |
| Footwear   | heelHeight, closureType, soleType                 |
| Hosiery    | length, thickness                                 |
| Headwear   | (none)                                            |
| Eyewear    | frameShape, lensType                              |
| Earwear    | closure                                           |
| Neckwear   | length                                            |
| Wristwear  | strapMaterial                                     |
| Anklewear  | hasBells                                          |
| Bags       | strapType, compartments                           |
| Waistwear  | buckleType, adjustable                            |

---

## MongoDB Atlas Vector Search Setup

To enable vector search, create a search index on the `wardrobe_items` collection:

```json
{
  "mappings": {
    "dynamic": false,
    "fields": {
      "vision_metadata.embedding": {
        "type": "knnVector",
        "dimensions": 512,
        "similarity": "cosine"
      },
      "owner_id": {
        "type": "filter"
      }
    }
  }
}
```

**Index name**: `wardrobe_vector_index`  
**Collection**: `wardrobe_items`  
**Database**: `wardly`

---

## Services Overview

### `openrouter_client.py`

OpenRouter async client (via `AsyncOpenAI`) initialized with `OPENROUTER_API_KEY` from environment variables. Used in Stage 1 preprocessing (`preprocessing_image`) for garment detection, category/sub-type classification, confidence scoring, bounding box extraction, and generating clarifying questions when needed.

### `groq_client.py` & `key_manager.py`

Groq vision analysis client with automatic API key rotation and token usage tracking (`key_manager.py`). Used in Stage 2 (`analyze_image`) for detailed, category-specific garment attribute extraction.

### `qwen_embeddings.py`

Generates text embeddings for wardrobe items and search queries (`generate_embedding`).

### `fashion_clip.py`

Wraps Marqo's FashionCLIP model loaded via `open_clip`:

- `generate_embedding(image_path)` — 512-dim image embedding
- `embed_query(text)` — 512-dim text embedding in the same latent space
- Lazy-loaded singleton pattern (model loads on first use)

### `segformer.py`

Human parsing using `mattmdjaga/segformer_b2_clothes`:

- Maps garment categories to SegFormer label names (Upper-clothes, Pants, Skirt, Dress, etc.)
- Generates transparent PNG cutout + mask + bounding box
- Raises `UnsupportedCategoryError` for unmapped categories

### `rembg_service.py`

Background removal for product/mannequin shots using `rembg`:

- Extracts the full foreground as a transparent PNG
- Generates alpha mask and bounding box
- Raises `UnusableImageError` if no foreground detected

### `app/config/` (`cloudinary_client.py`, `mongo_client.py`, `redis_client.py`)

Infrastructure configuration and clients:

- `cloudinary_client.py` — uploads images and builds on-the-fly thumbnail URLs
- `mongo_client.py` — async MongoDB & Beanie ODM initialization (`init_db`, `close_db`, `_mongo_safe`)
- `redis_client.py` — async Redis client for job queuing and rate/usage middleware

---

## Error Handling

Custom exceptions defined in `app/exceptions.py`:

| Exception                  | HTTP Status | Description                                           |
| -------------------------- | ----------- | ----------------------------------------------------- |
| `UnusableImageError`       | 422         | Image is too blurry, cropped, or has no clear garment |
| `UnsupportedCategoryError` | 400         | Garment category has no SegFormer label mapping       |

API routes handle these with appropriate HTTP status codes and descriptive error messages. Upstream LLM/API errors are caught and returned with appropriate 5xx status codes.

---

## Development

### Adding a New Service

1. Create the service file in `app/services/`
2. Implement the logic with lazy-loaded singleton pattern (if using ML models)
3. Import and use in the appropriate pipeline

### Adding a New Category

1. Add the category to `Category` enum in `app/models/wardrobe_schema.py`
2. Create a metadata model class
3. Add a new item subclass with the `Literal[Category.NEW_CATEGORY]` discriminator
4. Add the item class to the `WardrobeItem` union type
5. Update the SegFormer label mapping in `app/services/segformer.py` if needed

### Running Tests

```bash
uv run pytest
```

### Code Style

The project follows standard Python conventions. Key patterns:

- **Lazy-loaded singletons** for ML models (loaded on first use, cached globally)
- **`asyncio.to_thread`** for blocking operations (ML inference, network calls)
- **Pydantic v2** for all data validation and serialization
- **Structured output** with JSON schema validation for reliable LLM parsing
