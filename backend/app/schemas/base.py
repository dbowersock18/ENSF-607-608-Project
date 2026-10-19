# Shared settings for request and response models
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class ApiModel(BaseModel):
    # Python code uses snake_case (buyer_name); JSON uses camelCase (buyerName) to match
    # the frontend's TypeScript types. Requests may use either form.
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
