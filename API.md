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
      "status": "queued",
      "attempts": 3,
      "error": []
    }
  ]
}
```

#### Job Status Enum Values
- `"queued"`: Waiting in queue.
- `"processing"`: Currently undergoing AI background removal & analysis.
- `"completed"`: Processing complete, item added to wardrobe closet.
- `"failed"`: Processing failed.

#### Error Responses
- `400 Bad Request`: Unsupported image type or corrupted image content.
- `413 Request Entity Too Large`: Exceeds max file count (10) or max file size limit (10MB per file / 50MB total).

---

### 2.2 Synchronous Single Item Upload & AI Pipeline
Uploads a single item image and processes it synchronously (segmentation, background cutout, feature extraction, vector embedding, and database storage).

- **Method**: `POST`
- **Endpoint**: `/api/item`
- **Auth Required**: Optional / Form param (`owner_id`)
- **Headers**:
  - `Content-Type: multipart/form-data`

#### Form Data Parameters
| Field | Type | Required | Description |
|---|---|---|---|
| `file` | File | Yes | Image file to upload |
| `owner_id` | string | No | User ID (Defaults to `"user_123"`) |

#### Response (`200 OK`)
Returns the complete saved Wardrobe Item Document object.

#### Error Responses
- `400 Bad Request`: Unsupported category detected.
- `422 Unprocessable Entity`: Unusable image (e.g., no clothing detected).
- `503 Service Unavailable`: AI service temporarily unavailable.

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
      "category": "tops",
      "subType": "Shirt",
      "colors": {
        "primary": { "name": "Navy Blue", "rgb": [15, 32, 67] },
        "secondary": null
      },
      "material": "Cotton",
      "season": ["spring", "summer"],
      "occasion": ["casual", "workwear"],
      "image": {
        "url": "https://res.cloudinary.com/.../original.jpg",
        "segmented_url": "https://res.cloudinary.com/.../cutout.png"
      },
      "confidence": {
        "category": 0.98,
        "subType": 0.95,
        "colors": 0.92,
        "overall": 0.95
      },
      "metadata": {
        "neckline": "Collar",
        "sleeveLength": "Long Sleeve",
        "fit": "Regular Fit"
      }
    }
  ]
}
```

---

### 2.4 Fetch Pending / Processing Upload Jobs
Retrieves all active or pending upload jobs for the authenticated user to display processing status / progress indicators in the frontend.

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
      "status": "processing",
      "attempts_left": 3,
      "error": [],
      "created_at": "2026-09-03T12:05:00Z",
      "updated_at": "2026-09-03T12:05:05Z"
    }
  ]
}
```

---

### 2.5 Fetch All Items (Global / Admin / Testing)
Retrieves all wardrobe item documents directly from the database without authentication or filtering.

- **Method**: `GET`
- **Endpoint**: `/api/items`
- **Auth Required**: No

#### Response (`200 OK`)
Returns an array of raw MongoDB Wardrobe Item Documents.

---

## ✨ 3. Outfit Suggestions Endpoint (`/api/outfit-suggestions`)

### 3.1 Get AI Outfit Recommendations
Generates styled outfit combinations from the user's closet based on a natural language prompt (e.g., "I need an outfit for a summer wedding").

- **Method**: `POST`
- **Endpoint**: `/api/outfit-suggestions/`
- **Auth Required**: No (Pass `owner_id` in request body)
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
          "category": "tops",
          "reason": "Crisp navy button-down provides a clean, tailored base.",
          "image_url": "https://res.cloudinary.com/.../cutout.png"
        },
        {
          "item_id": "66d6a501a9b8c7d6e5f40456",
          "category": "bottoms",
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
- `502 Bad Gateway`: AI styling synthesis error.
- `503 Service Unavailable`: Styling service temporarily unavailable.

---

## 🤖 4. AI Agent Chat Endpoint (`/api/agent`)

### 4.1 Chat with Wardly AI Agent
Sends a message to the Wardly AI agent. The agent can maintain multi-turn chat history, answer fashion questions, and automatically call tools such as `generate_outfit`.

- **Method**: `POST`
- **Endpoint**: `/api/agent/chat`
- **Auth Required**: Yes (`Bearer <access_token>`)
- **Headers**:
  - `Content-Type: application/json`

#### Request Body
```json
{
  "message": "Can you recommend a casual outfit for rainy weather?",
  "conversation_id": "66d6b2f1e987654321fedcba"
}
```
*Note*: Set `conversation_id` to `null` on the first message to auto-generate a new conversation. Pass the returned `conversation_id` in subsequent requests to maintain context.

#### Response (`200 OK`)
```json
{
  "conversation_id": "66d6b2f1e987654321fedcba",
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
- `404 Not Found`: Resource or item not found.
- `503 Service Unavailable`: Wardly agent temporarily unavailable.

---

### 4.2 Fetch User Conversations List
Retrieves all conversation sessions owned by the authenticated user, sorted by creation timestamp (newest first).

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
- `401 Unauthorized`: Invalid or missing access token.
- `500 Internal Server Error`: Authenticated user profile missing ID.

---

### 4.3 Fetch Single Conversation Details
Retrieves details for a single conversation record owned by the authenticated user.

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
- `401 Unauthorized`: Invalid or missing access token.
- `404 Not Found`: Conversation not found or does not belong to the user.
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
- `401 Unauthorized`: Invalid or missing access token.
- `500 Internal Server Error`: Authenticated user profile missing ID.

---


## 📊 5. Dashboard Endpoint (`/api/dashboard`)

### 5.1 Token Usage & API Health Overview
Fetches real-time rate limit statistics, API key usage counters, model usage totals, and recent request logs. (Used by dashboard analytics UI).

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
  "by_function_today": [ ... ],
  "by_model_today": [ ... ],
  "recent": [ ... ]
}
```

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

### TypeScript / Axios Example: AI Agent Chat

```typescript
import axios from 'axios';

interface AgentChatRequest {
  message: string;
  conversation_id?: string | null;
}

interface AgentChatResponse {
  conversation_id: string;
  message: string;
  data: Array<{
    tool: string;
    data: any;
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
