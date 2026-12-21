import os
import traceback
from typing import Type, TypeVar

from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError

from app.models.llm.preprocessing import PreprocessingResponse

_client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY", ""),
)

T = TypeVar("T", bound=BaseModel)


async def _run_openrouter_classification(
    prompt: str,
    image_bytes: bytes,
    schema: Type[T],
    function_name: str,
    model = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
) -> T:
    import base64

    completion = await _client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": prompt},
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
        top_p=0.95,
        response_format={"type": "json_object"},
    )

    if not completion.choices:
        raise RuntimeError(
            f"OpenRouter returned no choices. "
            f"Model: {completion.model}"
        )

    message = completion.choices[0].message

    if message is None:
        raise RuntimeError(
            f"OpenRouter returned no message. "
            f"Model: {completion.model}"
        )

    content = message.content

    if content is None:
        raise RuntimeError(
            f"OpenRouter returned empty content. "
            f"Model: {completion.model}"
        )

    content = completion.choices[0].message.content

    if content is None:
        raise RuntimeError(
            f"Model returned no text content for {function_name} "
            "(possibly blocked by a safety filter)."
        )

    print(f"[{function_name}] model used:", completion.model)

    try:
        return schema.model_validate_json(content)
    except ValidationError as e:
        traceback.print_exc()
        raise RuntimeError(
            f"Model's response didn't match {schema.__name__} in {function_name}. "
            f"Raw output: {content}\n"
            f"Schema: {schema.model_json_schema()}"
        ) from e


async def preprocessing_image(prompt: str, image_bytes: bytes) -> PreprocessingResponse:
    return await _run_openrouter_classification(
        prompt=prompt,
        image_bytes=image_bytes,
        schema=PreprocessingResponse,
        function_name="classify_image",
    )


async def analyze_image(prompt: str, image_bytes: bytes, schema: Type[T]) -> T:
    return await _run_openrouter_classification(
        prompt=prompt,
        image_bytes=image_bytes,
        schema=schema,
        function_name="analyze_image",
    )