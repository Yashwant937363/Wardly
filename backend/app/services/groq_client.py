import base64
from typing import Type, TypeVar

import groq
from pydantic import BaseModel, ValidationError

from app.models.classification import ClassificationResult
from app.models.clothing_analysis import ClothingAnalysis
from app.models.outfit_suggestions import OutfitSuggestions
import app.services.key_manager as key_manager


def _create_completion(model: str, function_name: str, **kwargs):
    """
    Picks a Groq API key that already has >= 2x the function's required
    tokens free (both per-minute and per-day), reserves that budget against
    it, and only then makes the call -- no try-it-and-see-if-it-429s step.

    A retry only happens as a safety net if the call still somehow fails
    (e.g. usage data momentarily out of sync across processes); it is not
    the primary mechanism for avoiding rate limits.
    """
    tried_labels: set[str] = set()
    last_error: Exception | None = None

    for attempt in range(2):
        client, key_label, reserved_tokens = key_manager.reserve_client_for_function(
            function_name, model, exclude_labels=tried_labels
        )
        tried_labels.add(key_label)

        try:
            completion = client.chat.completions.create(model=model, **kwargs)
        except groq.RateLimitError as e:
            print(
                f"[groq_client] Unexpected 429 on key '{key_label}' for model '{model}' "
                f"despite headroom check -- releasing reservation and trying another key."
            )
            key_manager.release_reservation(key_label, model, reserved_tokens)
            last_error = e
            continue
        except Exception:
            # Any other failure: release the reservation so this key's
            # budget isn't permanently docked for a request that never
            # actually consumed tokens, then re-raise.
            key_manager.release_reservation(key_label, model, reserved_tokens)
            raise

        key_manager.finalize_usage(key_label, model, function_name, completion.usage, reserved_tokens)
        print(f"Token Usage ({function_name}) via '{key_label}':", completion.usage)
        return completion

    raise RuntimeError(
        f"Could not complete request for model '{model}' "
        f"(tried keys: {sorted(tried_labels)})."
    ) from last_error


def classify_image(prompt: str, image_bytes: bytes) -> ClassificationResult :
    completion = _create_completion(
        model="qwen/qwen3.6-27b",
        function_name="classify_image",
        messages=[
            {
                "role": "system",
                "content": prompt,
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{base64.b64encode(image_bytes).decode('utf-8')}"
                        },
                    }
                ],
            },
        ],
        temperature=0.3,
        max_completion_tokens=2048,
        top_p=0.95,
        reasoning_effort="none",
        stream=False,
        response_format={"type": "json_object"},
        stop=None,
    )

    print("output: ", completion.choices[0].message.content)

    if completion.choices[0].message.content is None:
        raise RuntimeError(
            "Gemini returned no text content for image classification "
            "(possibly blocked by a safety filter)."
        )

    try:
        data = ClassificationResult.model_validate_json(completion.choices[0].message.content)
    except ValidationError as e:
        raise RuntimeError(
            f"Gemini's response didn't match ClothingAnalysis. "
            f"Raw output: {completion.choices[0].message.content}"
        ) from e
    return data

T = TypeVar("T", bound=BaseModel)

def analyze_image(prompt: str, image_bytes: bytes, schema: Type[T]) -> T:
    completion = _create_completion(
        model="qwen/qwen3.6-27b",
        function_name="analyze_image",
        messages=[
            {
                "role": "system",
                "content": prompt,
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{base64.b64encode(image_bytes).decode('utf-8')}"
                        },
                    }
                ],
            },
        ],
        temperature=0.3,
        max_completion_tokens=2048,
        top_p=0.95,
        reasoning_effort="none",
        stream=False,
        response_format={"type": "json_object"},
        stop=None,
    )

    if completion.choices[0].message.content is None:
            raise RuntimeError(
                "Groq returned no text content for image analyze"
                "(possibly blocked by a safety filter)."
            )
    
    try:
        data = schema.model_validate_json(completion.choices[0].message.content)
        
    except ValidationError as e:
        raise RuntimeError(
            f"Groq's response didn't match {schema.__name__}"
            f"Raw output: {completion.choices[0].message.content}"
            f'Schema: {schema.model_json_schema()}'
        ) from e
    return data

def get_recommandations(system_prompt: str, user_prompt: str) -> OutfitSuggestions:
    completion = _create_completion(
        model="openai/gpt-oss-120b",
        function_name="get_recommandations",
        messages=[
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ],
        temperature=0.3,
        max_completion_tokens=2048,
        top_p=0.95,
        reasoning_effort="medium",
        stream=False,
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "outfit_suggestion",
                "schema": OutfitSuggestions.model_json_schema()
            }
        },
        stop=None,
    )

    if completion.choices[0].message.content is None:
        raise RuntimeError("Model returned no output for outfit suggestions.")

    try:
        data = OutfitSuggestions.model_validate_json(completion.choices[0].message.content)
    except ValidationError as e:
        raise RuntimeError(
            f"Model's response didn't match OutfitSuggestions schema. "
            f"Raw output: {completion.choices[0].message.content}"
        ) from e

    return data