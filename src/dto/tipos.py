from decimal import Decimal
from typing import Annotated

from pydantic import PlainSerializer

Dinheiro = Annotated[Decimal, PlainSerializer(float, return_type=float)]
