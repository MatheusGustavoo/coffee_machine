from decimal import Decimal
from typing import Annotated

from pydantic import PlainSerializer

MINIMO_ID_BANCO = -2_147_483_648
MAXIMO_ID_BANCO = 2_147_483_647

Dinheiro = Annotated[Decimal, PlainSerializer(float, return_type=float)]
