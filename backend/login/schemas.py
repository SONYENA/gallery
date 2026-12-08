from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class LoginRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {"identifier": "gallery_user", "password": "gallery1234"}
        }
    )

    identifier: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=254)
    ] = Field(description="아이디 또는 이메일")
    password: str = Field(min_length=1, max_length=64, description="비밀번호")


class RefreshRequest(BaseModel):
    refresh_token: str = Field(
        min_length=1, max_length=128, description="로그인 응답으로 받은 refresh_token"
    )


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(description="access_token 만료까지 남은 시간(초)")
    refresh_token: str = Field(
        description="access_token이 만료되면 `POST /login/refresh`에 보낸다. 한 번 쓰면 새것으로 바뀐다"
    )
    refresh_expires_in: int = Field(description="refresh_token 만료까지 남은 시간(초)")
