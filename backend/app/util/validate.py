from typing import Type, TypeVar
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


def validate_data(data: dict | str, schema: Type[T]) -> T:
    """
    Validate a dictionary or JSON string against a Pydantic model.

    Args:
        data: Dictionary or JSON string.
        schema: Pydantic model class.

    Returns:
        An instance of the validated model.

    Raises:
        RuntimeError: If validation fails.
    """
    try:
        if isinstance(data, str):
            return schema.model_validate_json(data)
        else:
            return schema.model_validate(data)

    except ValidationError as e:
        raise RuntimeError(
            f"Data doesn't match {schema.__name__} schema.\n"
            f"Validation errors:\n{e}"
        ) from e