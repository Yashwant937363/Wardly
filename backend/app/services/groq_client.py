import base64
import json
from typing import Any, Type, TypeVar

import groq
from pydantic import BaseModel, ValidationError

from app.models.classification import ClassificationResult
from app.models.llm.base import LLMResponse
from app.models.llm.preprocessing import PreprocessingResponse
from app.models.outfit_suggestions import OutfitSuggestions
import app.services.key_manager as key_manager


async def _create_completion(
    models: list[str],
    function_name: str,
    **kwargs,
):
    """
    Tries the provided models in order.

    For each model:
      - 429 RateLimitError -> try another API key.
      - 503 over-capacity -> try the next model.
      - Any other error -> raise immediately.
    """

    last_error: Exception | None = None

    for model in models:
        tried_labels: set[str] = set()

        for attempt in range(3):
            client, key_label, reserved_tokens = (
                await key_manager.reserve_client_for_function(
                    function_name,
                    model,
                    exclude_labels=tried_labels,
                )
            )

            tried_labels.add(key_label)

            try:
                completion = client.chat.completions.create(
                    model=model,
                    **kwargs,
                )

            except groq.RateLimitError as e:
                print(
                    f"[groq_client] Rate limit on key '{key_label}' "
                    f"for model '{model}': {e}"
                )

                await key_manager.release_reservation(
                    key_label,
                    model,
                    reserved_tokens,
                )

                last_error = e
                continue

            except groq.InternalServerError as e:
                await key_manager.release_reservation(
                    key_label,
                    model,
                    reserved_tokens,
                )

                error_message = str(e).lower()

                if "over capacity" in error_message:
                    print(
                        f"[groq_client] Model '{model}' is over capacity. "
                        f"Trying next model."
                    )

                    last_error = e
                    break

                raise

            except Exception:
                await key_manager.release_reservation(
                    key_label,
                    model,
                    reserved_tokens,
                )
                raise

            await key_manager.finalize_usage(
                key_label,
                model,
                function_name,
                completion.usage,
                reserved_tokens,
            )

            print(
                f"Token Usage ({function_name}) "
                f"via '{key_label}' using '{model}':",
                completion.usage,
            )

            return completion

        else:
            # All available keys were exhausted for this model.
            continue

    raise RuntimeError(
        f"Could not complete request using models: {models}"
    ) from last_error


T = TypeVar("T", bound=LLMResponse)


async def _run_vision_classification(
    prompt: str,
    image_bytes: bytes,
    schema: Type[T],
    function_name: str,
) -> T:
    completion = await _create_completion(
        models=["qwen/qwen3.8-27b"],
        function_name=function_name,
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

    content = completion.choices[0].message.content

    if content is None:
        raise RuntimeError(
            f"Model returned no text content for {function_name} "
            "(possibly blocked by a safety filter)."
        )

    try:
        return schema.model_validate_json(content)
    except ValidationError as e:
        raise RuntimeError(
            f"Model's response didn't match {schema.__name__} in {function_name}. "
            f"Raw output: {content}\n"
            f"Schema: {schema.model_json_schema()}"
        ) from e


async def preprocessing_image(prompt: str, image_bytes: bytes) -> PreprocessingResponse:
    return await _run_vision_classification(
        prompt=prompt,
        image_bytes=image_bytes,
        schema=PreprocessingResponse,
        function_name="classify_image",
    )


async def analyze_image(prompt: str, image_bytes: bytes, schema: Type[T]) -> T:
    return await _run_vision_classification(
        prompt=prompt,
        image_bytes=image_bytes,
        schema=schema,
        function_name="analyze_image",
    )


async def get_recommandations(system_prompt: str, user_prompt: str) -> OutfitSuggestions:
    completion = await _create_completion(
        models=["openai/gpt-oss-120b", "openai/gpt-oss-20b"],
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


def format_item_context(item: Any) -> str:
    """Format wardrobe item metadata into a readable string for the LLM."""
    colors_info = ""
    if getattr(item, "colors", None):
        primary = getattr(item.colors, "primary_color_family", "")
        dom = getattr(item.colors, "dominant", [])
        dominant_str = (
            ", ".join([f"{c.name} ({c.percentage}%)" for c in dom])
            if dom
            else ""
        )
        colors_info = (
            f"Primary family: {primary}. Dominant colors: {dominant_str}"
        )
    elif isinstance(item, dict) and "colors" in item:
        colors_dict = item.get("colors", {})
        primary = colors_dict.get("primary_color_family", "")
        dom = colors_dict.get("dominant", [])
        dominant_str = (
            ", ".join([f"{c.get('name', '')} ({c.get('percentage', '')}%)" for c in dom])
            if dom
            else ""
        )
        colors_info = (
            f"Primary family: {primary}. Dominant colors: {dominant_str}"
        )

    name = getattr(item, "name", None) or (item.get("name") if isinstance(item, dict) else "")
    category = getattr(item, "category", None) or (item.get("category") if isinstance(item, dict) else "")
    subType = getattr(item, "subType", None) or (item.get("subType") if isinstance(item, dict) else "N/A")
    material = getattr(item, "material", None) or (item.get("material") if isinstance(item, dict) else "")
    season = getattr(item, "season", None) or (item.get("season") if isinstance(item, dict) else [])
    occasion = getattr(item, "occasion", None) or (item.get("occasion") if isinstance(item, dict) else [])
    metadata = getattr(item, "metadata", None) or (item.get("metadata") if isinstance(item, dict) else {})

    context_parts = [
        f"Item Name: {name}",
        f"Category: {category}",
        f"Subtype: {subType or 'N/A'}",
        f"Material: {material}",
        f"Colors: {colors_info}",
        f"Season: {', '.join(season) if season else 'N/A'}",
        f"Occasion: {', '.join(occasion) if occasion else 'N/A'}",
        f"Additional Details: {metadata}",
    ]

    return "\n".join(context_parts)


async def generate_item_description(item: Any) -> str:
    """Use an LLM model via Groq to generate a rich visual description of the wardrobe item."""
    item_context = format_item_context(item)
    system_prompt = (
        "You are a fashion expert assistant. "
        "Your task is to write a detailed, natural language visual description "
        "of a wardrobe item based on its metadata. "
        "Focus on visual characteristics, garment type, style, color, fabric, "
        "suitable occasions, and aesthetic features. "
        "Keep the description clear, descriptive, and concise (2 to 4 sentences). "
        'Return the result ONLY as valid JSON using this exact format: {"description": "your description here"}. '
        "Do not include markdown, explanations, or any text outside the JSON."
    )
    user_prompt = (
        f"Generate a detailed visual and fashion description for this item:\n\n{item_context}"
    )

    completion = await _create_completion(
        models=["qwen/qwen3.8-27b"],
        function_name="generate_item_description",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
        max_completion_tokens=2048,
        top_p=0.95,
        reasoning_effort="none",
        stream=False,
        response_format={"type": "json_object"},
        stop=None,
    )

    content = completion.choices[0].message.content
    if not content:
        raise RuntimeError("LLM returned no text content for item description.")

    try:
        result: dict[str, Any] = json.loads(content.strip())
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"LLM returned invalid JSON for item description: {content}") from exc

    description = result.get("description")
    if not isinstance(description, str) or not description.strip():
        raise RuntimeError(f"LLM JSON missing valid 'description': {content}")

    return description.strip()