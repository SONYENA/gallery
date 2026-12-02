import re
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationInfo,
    field_validator,
)

USERNAME_PATTERN = re.compile(r"[a-z0-9_]+")


def _check_username(value: str) -> str:
    # 골뱅이(@)를 허용하지 않으므로 로그인 시 아이디와 이메일이 겹치지 않는다.
    if not USERNAME_PATTERN.fullmatch(value):
        raise ValueError("아이디는 영문, 숫자, 밑줄(_)만 사용할 수 있습니다.")
    return value


Username = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, min_length=4, max_length=20
    ),
    AfterValidator(_check_username),
]


class SignupRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "gallery_user",
                "password": "gallery1234",
                "password_confirm": "gallery1234",
            }
        }
    )

    username: Username = Field(description="아이디 (4~20자, 영문·숫자·밑줄)")
    password: str = Field(min_length=8, max_length=64, description="비밀번호 (8~64자)")
    password_confirm: str = Field(max_length=64, description="비밀번호 확인")

    @field_validator("password_confirm")
    @classmethod
    def _passwords_match(cls, value: str, info: ValidationInfo) -> str:
        # password 자체가 유효하지 않으면 info.data에 없으므로 그 오류만 보여준다.
        if "password" in info.data and value != info.data["password"]:
            raise ValueError("비밀번호가 일치하지 않습니다.")
        return value
