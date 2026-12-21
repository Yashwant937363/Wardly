# Wardly Backend API Documentation

This document provides complete API reference documentation for frontend developers integrating with the Wardly backend.

---

## 🌐 Base URL & Conventions

- **Base URL**: `http://localhost:8000` (or your configured backend host)
- **Content Type**: `application/json` (unless specifying `multipart/form-data` for file uploads)
- **Authentication**: Bearer Token Authentication via `Authorization` HTTP Header

```http
Authorization: Bearer <access_token>
```

---

## 🔐 1. Authentication Endpoints (`/api/auth`)

### 1.1 Google Authentication Login
Exchanges a Google OAuth ID token for a Wardly JWT access token and user profile.

- **Method**: `POST`
- **Endpoint**: `/api/auth/google`
- **Auth Required**: No
- **Headers**:
  - `Content-Type: application/json`

#### Request Body
```json
{
  "id_token": "string (Google OAuth ID Token)"
}
```

#### Response (`200 OK`)
```json
{
  "access_token": "eyJhbGciOiJIUzI1Ni...",
  "token_type": "bearer",
  "user": {
    "_id": "64f1ab23c4e5f...",
    "email": "user@example.com",
    "username": "John Doe",
    "avatar_url": "https://lh3.googleusercontent.com/...",
    "gender": "male",
    "style_preferences": {
      "styles": ["casual", "streetwear"],
      "favorite_colors": ["blue", "black"]
    },
    "provider": "google",
    "provider_user_id": "1234567890",
    "role": "user",
    "plan": "free",
    "created_at": "2026-09-03T12:00:00Z",
    "updated_at": "2026-09-03T12:00:00Z"
  }
}
```

#### Error Responses
- `401 Unauthorized`: Invalid Google ID token.

---

### 1.2 Validate Token / Get Current User
Validates a JWT token passed in the query parameters and returns the current user profile.

- **Method**: `GET`
- **Endpoint**: `/api/auth/`
- **Auth Required**: No (Token passed via query param)

#### Query Parameters
| Parameter | Type | Required | Description |
|---|---|---|---|
| `token` | string | Yes | JWT Access Token |

#### Response (`200 OK`)
```json
{
  "_id": "64f1ab23c4e5f...",
  "email": "user@example.com",
  "username": "John Doe",
  "avatar_url": "https://lh3.googleusercontent.com/...",
  "gender": "male",
  "style_preferences": {
    "styles": ["casual"],
    "favorite_colors": ["blue"]
  },
  "provider": "google",
  "provider_user_id": "1234567890",
  "role": "user",
  "plan": "free",
  "created_at": "2026-09-03T12:00:00Z",
  "updated_at": "2026-09-03T12:00:00Z"
}
```

#### Error Responses
- `401 Unauthorized`: Invalid or expired token.
- `404 Not Found`: User not found.

---

## 👔 2. Wardrobe Item Endpoints (`/api/item` & `/api/items`)

### 2.1 Bulk Item Upload (Async Queue)
Uploads up to 10 wardrobe item images concurrently to Cloudinary and queues them for asynchronous AI segmentation and classification processing.

- **Method**: `POST`
- **Endpoint**: `/api/item/upload`
- **Auth Required**: Yes (`Bearer <access_token>`)
- **Headers**:
  - `Content-Type: multipart/form-data`

#### Form Data Parameters
| Field | Type | Limits | Description |
|---|---|---|---|
| `images` | File[] | Max 10 files, Max 10MB/file, Max 50MB total. Types: `image/jpeg`, `image/png`, `image/webp` | Wardrobe item images to process |

#### Response (`200 OK`)
```json
{
  "message": "Images uploaded successfully.",
  "count": 2,
  "total_size": 2450112,
  "jobs": [
    {
      "id": "66d6a1f8e123456789abcdef",
      "image_url": "https://res.cloudinary.com/.../image.jpg",
      "stage": "preprocessing",
      "status": "queued",
      "attempts": 3,
      "error": []
    }
  ]
}
```

#### Job Stage Enum Values
- `"preprocessing"`: Image background removal, cropping, and validation.
- `"analysing"`: AI category detection, metadata extraction, and vector embedding.
- `"completed"`: Pipeline finished; item saved to wardrobe closet.

#### Job Status Enum Values
- `"queued"`: Waiting in queue.
- `"processing"`: Currently undergoing AI processing stage.
- `"waiting_for_user"`: Needs user input (answering ambiguous questions before continuing).
- `"completed"`: Processing complete, item added to wardrobe closet.
- `"failed"`: Processing failed.
- `"rejected"`: Image rejected (e.g. non-clothing item detected).

#### Error Responses
- `400 Bad Request`: Unsupported image type or corrupted image content.
- `401 Unauthorized`: Missing or invalid Bearer token.
- `413 Request Entity Too Large`: Exceeds max file count (10) or max file size limit (10MB per file / 50MB total).
- `500 Internal Server Error`: Cloudinary upload failure.

---

### 2.2 Submit User Input for Upload Job
Submits answers to AI clarifying questions when an upload job status is `"waiting_for_user"`. Upon submission, re-queues the job into Redis to resume processing.

- **Method**: `POST`
- **Endpoint**: `/api/item/user-input`
- **Auth Required**: Yes (`Bearer <access_token>`)
- **Headers**:
  - `Content-Type: application/json`

#### Request Body
```json
{
  "job_id": "66d6a1f8e123456789abcdef",
  "answers": {
    "q1": {
      "question": "Please specify the clothing category.",
      "answer": "Topwear"
    }
  }
}
```

#### Response (`200 OK`)
```json
{
  "message": "User input recorded and job re-queued for processing.",
  "job_id": "66d6a1f8e123456789abcdef",
  "stage": "preprocessing",
  "status": "queued"
}
```

#### Error Responses
- `400 Bad Request`: Invalid `job_id` format, or job is not in `"waiting_for_user"` status.
- `401 Unauthorized`: Missing or invalid Bearer token.
- `403 Forbidden`: Authenticated user does not own this job.
- `404 Not Found`: Job ID not found.

---

### 2.3 Fetch Authenticated User's Closet Items
Retrieves all completed wardrobe items for the authenticated user.

- **Method**: `GET`
- **Endpoint**: `/api/item/all`
- **Auth Required**: Yes (`Bearer <access_token>`)

#### Response (`200 OK`)
```json
{
  "message": "wardrobe items fetched",
  "data": [
    {
      "_id": "66d6a501a9b8c7d6e5f40123",
      "owner_id": "64f1ab23c4e5f...",
      "name": "Navy Blue Cotton Shirt",
      "category": "topwear",
      "subType": "Shirt",
      "colors": {
        "dominant": [
          { "name": "Navy Blue", "rgb": [15, 32, 67], "percentage": 90 }
        ],
        "primary_color_family": "Blue"
      },
      "material": "Cotton",
      "season": ["Spring", "Summer"],
      "occasion": ["Casual", "Workwear"],
      "image": {
        "original_url": "https://res.cloudinary.com/.../original.jpg",
        "segmented_url": "https://res.cloudinary.com/.../cutout.png",
        "thumbnail_url": "https://res.cloudinary.com/.../thumb.jpg"
      },
      "confidence": {
        "overall": 0.95,
        "category": 0.98,
        "color": 0.92,
        "fabric": 0.90
      },
      "image_embeddings": [0.012, -0.045],
      "text_embeddings": [0.003, 0.081],
      "metadata": {
        "neckline": "Collar",
        "sleeveLength": "Long Sleeve",
        "fit": "Regular Fit"
      }
    }
  ]
}
```

#### Error Responses
- `401 Unauthorized`: Missing or invalid Bearer token.

---

### 2.4 Fetch Pending / Processing Upload Jobs
Retrieves all active or pending upload jobs for the authenticated user to display processing progress or render clarifying question prompts in the UI.

- **Method**: `GET`
- **Endpoint**: `/api/item/pending`
- **Auth Required**: Yes (`Bearer <access_token>`)

#### Response (`200 OK`)
```json
{
  "message": "wardrobe pending items fetched",
  "data": [
    {
      "_id": "66d6a1f8e123456789abcdef",
      "owner_id": "64f1ab23c4e5f...",
      "image_url": "https://res.cloudinary.com/.../image.jpg",
      "original_image_url": "https://res.cloudinary.com/.../image.jpg",
      "cropped_image_url": null,
      "stage": "preprocessing",
      "status": "waiting_for_user",
      "preprocessing_attempts_left": 3,
      "analysis_attempts_left": 3,
      "preprocessing_questions": [
        {
          "id": "q1",
          "question": "Is this item topwear or outerwear?",
          "type": "single_choice",
          "options": ["topwear", "outerwear"],
          "answer": null,
          "reason": "Image layout ambiguity"
        }
      ],
      "analysis_questions": [],
      "attempts_left": 3,
      "error": [],
      "completed_at": null,
      "created_at": "2026-09-03T12:05:00Z",
      "updated_at": "2026-09-03T12:05:05Z"
    }
  ]
}
```

#### Error Responses
- `401 Unauthorized`: Missing or invalid Bearer token.

---

### 2.5 Fetch All Items (Global / Admin / Testing)
Retrieves all wardrobe item documents directly from the database without authentication or filtering.

- **Method**: `GET`
- **Endpoint**: `/api/items`
- **Auth Required**: No

#### Response (`200 OK`)
Returns an array of raw MongoDB Wardrobe Item Documents.

#### Error Responses
- `500 Internal Server Error`: Database query error.

---

## ✨ 3. Outfit Suggestions Endpoint (`/api/outfit-suggestions`)

### 3.1 Get AI Outfit Recommendations
Generates styled outfit combinations from the user's closet based on a natural language prompt (e.g., "I need an outfit for a summer wedding").

- **Method**: `POST`
- **Endpoint**: `/api/outfit-suggestions/`
- **Auth Required**: No (Pass `owner_id` in request body; defaults to `"user_123"`)
- **Headers**:
  - `Content-Type: application/json`

#### Request Body
```json
{
  "query": "What should I wear for a business casual dinner?",
  "owner_id": "64f1ab23c4e5f..."
}
```

#### Response (`200 OK`)
```json
{
  "combinations": [
    {
      "title": "Smart Casual Evening Look",
      "items": [
        {
          "item_id": "66d6a501a9b8c7d6e5f40123",
          "category": "topwear",
          "reason": "Crisp navy button-down provides a clean, tailored base.",
          "image_url": "https://res.cloudinary.com/.../cutout.png"
        },
        {
          "item_id": "66d6a501a9b8c7d6e5f40456",
          "category": "bottomwear",
          "reason": "Beige chinos complement the navy shirt perfectly.",
          "image_url": "https://res.cloudinary.com/.../cutout.png"
        }
      ],
      "styling_notes": "Tuck in the shirt and roll the sleeves slightly for a relaxed yet sharp aesthetic."
    }
  ]
}
```

#### Error Responses
- `400 Bad Request`: Query string cannot be empty.
- `404 Not Found`: No wardrobe items found in user's closet.
- `502 Bad Gateway`: AI styling synthesis error or item selection mismatch.
- `503 Service Unavailable`: Styling service temporarily unavailable.

---

## 🤖 4. AI Agent Chat Endpoints (`/api/agent`)

### 4.1 Chat with Wardly AI Agent
Sends a message to the Wardly AI agent. The agent maintains multi-turn chat history, answers fashion questions, and automatically executes tool calls such as `generate_outfit`.

- **Method**: `POST`
- **Endpoint**: `/api/agent/chat`
- **Auth Required**: Yes (`Bearer <access_token>`)
- **Headers**:
  - `Content-Type: application/json`

#### Request Body
```json
{
  "message": "Can you recommend a casual outfit for rainy weather?",
  "conversation_id": "66d6b000e987654321fed000"
}
```
*Note*: Set `conversation_id` to `null` or omit it on the first message to auto-generate a new conversation. Pass the returned `conversation_id` in subsequent requests to preserve multi-turn context.

#### Response (`200 OK`)
```json
{
  "conversation_id": "66d6b000e987654321fed000",
  "messages": [
    {
      "id": "66d6b2f1e987654321fedcba",
      "conversation_id": "66d6b000e987654321fed000",
      "owner_id": "64f1ab23c4e5f123456789ab",
      "role": "user",
      "content": "Can you recommend a casual outfit for rainy weather?",
      "tool_calls": [],
      "created_at": "2026-09-03T19:24:00Z"
    },
    {
      "id": "66d6b2f2e987654321fedcbb",
      "conversation_id": "66d6b000e987654321fed000",
      "owner_id": "64f1ab23c4e5f123456789ab",
      "role": "assistant",
      "content": "Here is a stylish option for a rainy day:",
      "tool_calls": [
        {
          "id": "call_abc123",
          "name": "generate_outfit",
          "arguments": {
            "query": "rainy weather casual outfit"
          },
          "message": null,
          "result": {
            "tool": "generate_outfit",
            "data": {
              "combinations": [
                {
                  "title": "Rainy Day Casual",
                  "items": [
                    {
                      "item_id": "66d6a501a9b8c7d6e5f40789",
                      "category": "outerwear",
                      "reason": "Water-resistant jacket keeps you dry.",
                      "image_url": "https://res.cloudinary.com/.../cutout.png"
                    }
                  ],
                  "styling_notes": "Pair with waterproof boots."
                }
              ]
            }
          }
        }
      ],
      "created_at": "2026-09-03T19:24:04Z"
    }
  ]
}
```

#### Error Responses
- `400 Bad Request`: Empty message string.
- `401 Unauthorized`: Missing or invalid Bearer token.
- `404 Not Found`: Conversation or resource not found.
- `500 Internal Server Error`: Authenticated user profile missing ID.
- `503 Service Unavailable`: Wardly agent temporarily unavailable.

---

### 4.2 Fetch User Conversations List
Retrieves all conversation sessions owned by the authenticated user, sorted by creation timestamp descending.

- **Method**: `GET`
- **Endpoint**: `/api/agent/conversations`
- **Auth Required**: Yes (`Bearer <access_token>`)

#### Response (`200 OK`)
```json
[
  {
    "_id": "66d6b000e987654321fed000",
    "owner_id": "64f1ab23c4e5f123456789ab",
    "title": "Can you recommend a casual outfit for rainy weather?",
    "created_at": "2026-09-03T19:24:00Z",
    "updated_at": "2026-09-03T19:24:04Z"
  }
]
```

#### Error Responses
- `401 Unauthorized`: Missing or invalid Bearer token.
- `500 Internal Server Error`: Authenticated user profile missing ID.

---

### 4.3 Fetch Single Conversation Details
Retrieves details for a specific conversation session owned by the authenticated user.

- **Method**: `GET`
- **Endpoint**: `/api/agent/conversations/{conversation_id}`
- **Auth Required**: Yes (`Bearer <access_token>`)

#### Path Parameters
| Parameter | Type | Required | Description |
|---|---|---|---|
| `conversation_id` | string | Yes | 24-character hexadecimal MongoDB ObjectId of the conversation |

#### Response (`200 OK`)
```json
{
  "_id": "66d6b000e987654321fed000",
  "owner_id": "64f1ab23c4e5f123456789ab",
  "title": "Can you recommend a casual outfit for rainy weather?",
  "created_at": "2026-09-03T19:24:00Z",
  "updated_at": "2026-09-03T19:24:04Z"
}
```

#### Error Responses
- `401 Unauthorized`: Missing or invalid Bearer token.
- `404 Not Found`: Conversation not found or does not belong to user.
- `500 Internal Server Error`: Authenticated user profile missing ID.

---

### 4.4 Fetch Conversation Messages History
Retrieves all historical message documents for a specific conversation owned by the authenticated user, ordered chronologically.

- **Method**: `GET`
- **Endpoint**: `/api/agent/conversations/{conversation_id}/messages`
- **Auth Required**: Yes (`Bearer <access_token>`)

#### Path Parameters
| Parameter | Type | Required | Description |
|---|---|---|---|
| `conversation_id` | string | Yes | 24-character hexadecimal MongoDB ObjectId of the conversation |

#### Response (`200 OK`)
```json
[
  {
    "id": "66d6b2f1e987654321fedcba",
    "conversation_id": "66d6b000e987654321fed000",
    "owner_id": "64f1ab23c4e5f123456789ab",
    "role": "user",
    "content": "Can you recommend a casual outfit for rainy weather?",
    "tool_calls": [],
    "created_at": "2026-09-03T19:24:00Z"
  },
  {
    "id": "66d6b2f2e987654321fedcbb",
    "conversation_id": "66d6b000e987654321fed000",
    "owner_id": "64f1ab23c4e5f123456789ab",
    "role": "assistant",
    "content": "Here is a stylish option for a rainy day:",
    "tool_calls": [
      {
        "id": "call_abc123",
        "name": "generate_outfit",
        "arguments": {
          "query": "rainy weather casual outfit"
        },
        "message": null,
        "result": {
          "tool": "generate_outfit",
          "data": {
            "combinations": [
              {
                "title": "Rainy Day Casual",
                "items": [
                  {
                    "item_id": "66d6a501a9b8c7d6e5f40789",
                    "category": "outerwear",
                    "reason": "Water-resistant jacket keeps you dry.",
                    "image_url": "https://res.cloudinary.com/.../cutout.png"
                  }
                ],
                "styling_notes": "Pair with waterproof boots."
              }
            ]
          }
        }
      }
    ],
    "created_at": "2026-09-03T19:24:04Z"
  }
]
```

#### Error Responses
- `400 Bad Request`: Invalid conversation ID format.
- `401 Unauthorized`: Missing or invalid Bearer token.
- `500 Internal Server Error`: Authenticated user profile missing ID.

---

## 📊 5. Dashboard Endpoint (`/api/dashboard`)

### 5.1 Token Usage & API Health Overview
Fetches real-time rate limit statistics, API key usage counters, model usage totals, and recent request logs.

- **Method**: `GET`
- **Endpoint**: `/api/dashboard/overview`
- **Auth Required**: No

#### Response (`200 OK`)
```json
{
  "generated_at": "2026-09-03T15:22:00Z",
  "keys": [
    {
      "label": "groq-key-1",
      "active": true,
      "models": {
        "llama-3.3-70b-versatile": {
          "minute": { "tokens": 120, "requests": 2, "tpm_limit": 6000, "rpm_limit": 30 },
          "day": { "tokens": 1500, "requests": 25, "tpd_limit": 100000, "rpd_limit": 1000 }
        }
      }
    }
  ],
  "totals_today": { "tokens": 1500, "requests": 25 },
  "totals_minute": { "tokens": 120, "requests": 2 },
  "by_function_today": [],
  "by_model_today": [],
  "recent": []
}
```

#### Error Responses
- `500 Internal Server Error`: Metric accumulation error.

---

## 💡 Frontend Code Examples

### JavaScript / Fetch Example: Authenticated Bulk Upload

```javascript
async function uploadWardrobeImages(files, authToken) {
  const formData = new FormData();
  files.forEach((file) => {
    formData.append('images', file);
  });

  const response = await fetch('http://localhost:8000/api/item/upload', {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${authToken}`
    },
    body: formData
  });

  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(errorData.detail || 'Upload failed');
  }

  const data = await response.json();
  return data; // Returns list of queued processing jobs
}
```

### TypeScript / Axios Example: Submit Clarifying User Input

```typescript
import axios from 'axios';

interface UserInputAnswer {
  question: string;
  answer: string | string[];
}

interface SubmitUserInputPayload {
  job_id: string;
  answers: Record<string, UserInputAnswer>;
}

interface SubmitUserInputResponse {
  message: string;
  job_id: string;
  stage: string;
  status: string;
}

async function submitJobAnswers(
  jobId: string,
  answers: Record<string, UserInputAnswer>,
  authToken: string
): Promise<SubmitUserInputResponse> {
  const response = await axios.post<SubmitUserInputResponse>(
    'http://localhost:8000/api/item/user-input',
    {
      job_id: jobId,
      answers: answers
    },
    {
      headers: {
        Authorization: `Bearer ${authToken}`,
        'Content-Type': 'application/json'
      }
    }
  );

  return response.data;
}
```

### TypeScript / Axios Example: AI Agent Chat

```typescript
import axios from 'axios';

interface AgentChatRequest {
  message: string;
  conversation_id?: string | null;
}

interface AgentChatResponse {
  conversation_id: string;
  messages: Array<{
    id: string;
    conversation_id: string;
    owner_id: string;
    role: string;
    content: string;
    tool_calls: Array<{
      id: string;
      name: string;
      arguments: Record<string, any>;
      result?: any;
    }>;
    created_at: string;
  }>;
}

async function sendAgentMessage(
  message: string,
  conversationId: string | null,
  authToken: string
): Promise<AgentChatResponse> {
  const response = await axios.post<AgentChatResponse>(
    'http://localhost:8000/api/agent/chat',
    {
      message,
      conversation_id: conversationId,
    },
    {
      headers: {
        Authorization: `Bearer ${authToken}`,
        'Content-Type': 'application/json',
      },
    }
  );

  return response.data;
}
```
