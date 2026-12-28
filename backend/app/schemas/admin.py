from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AdminLoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=8, max_length=128)


class AdminLoginResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    access_token: str
    token_type: Literal["Bearer"] = "Bearer"
    expires_in_seconds: int
    username: str
    role: Literal["administrator", "reviewer"]


class AdminMeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    admin_id: UUID
    username: str
    role: Literal["administrator", "reviewer"]


class LogoutResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    logged_out: Literal[True]
