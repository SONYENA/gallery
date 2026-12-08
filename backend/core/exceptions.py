from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException


class FieldError(BaseModel):
    field: str
    message: str


class ErrorResponse(BaseModel):
    code: str
    message: str
    errors: list[FieldError] = []


class AppError(Exception):
    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        field: str | None = None,
        headers: dict[str, str] | None = None,
        errors: list[FieldError] | None = None,
    ):
        super().__init__(message)
        self.status_code = status_code
        self.headers = headers
        self.body = ErrorResponse(
            code=code,
            message=message,
            errors=errors or ([FieldError(field=field, message=message)] if field else []),
        )


def _translate(error: dict) -> str:
    ctx = error.get("ctx", {})
    match error["type"]:
        case "missing":
            return "필수 입력 항목입니다."
        case "string_too_short" if ctx["min_length"] == 1:
            return "필수 입력 항목입니다."
        case "string_too_short":
            return f"{ctx['min_length']}자 이상 입력해 주세요."
        case "string_too_long":
            return f"{ctx['max_length']}자 이하로 입력해 주세요."
        case "string_type":
            return "문자열로 입력해 주세요."
        case "value_error":
            return str(ctx["error"])
        case "json_invalid":
            return "JSON 형식이 올바르지 않습니다."
        case _:
            return "입력값이 올바르지 않습니다."


def _field_name(loc: tuple) -> str:
    # ("body", "tags", 0)처럼 목록 항목 오류는 위치 번호 대신 목록의 필드 이름("tags")을 쓴다.
    names = [part for part in loc if isinstance(part, str)]
    return names[-1] if names else "body"


async def _handle_app_error(_: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        exc.body.model_dump(), status_code=exc.status_code, headers=exc.headers
    )


_HTTP_ERRORS = {
    400: ("BAD_REQUEST", "요청 형식이 올바르지 않습니다."),
    404: ("NOT_FOUND", "요청한 주소를 찾을 수 없습니다."),
    405: ("METHOD_NOT_ALLOWED", "지원하지 않는 요청 방식입니다."),
}


async def _handle_http_error(_: Request, exc: HTTPException) -> JSONResponse:
    # FastAPI·Starlette가 직접 내는 오류(없는 주소, 본문 해석 실패 등)도 같은 형식으로 맞춘다.
    code, message = _HTTP_ERRORS.get(
        exc.status_code, ("HTTP_ERROR", "요청을 처리할 수 없습니다.")
    )
    return JSONResponse(
        ErrorResponse(code=code, message=message).model_dump(),
        status_code=exc.status_code,
        headers=getattr(exc, "headers", None),
    )


async def _handle_validation_error(
    _: Request, exc: RequestValidationError
) -> JSONResponse:
    # FastAPI 기본 422 응답은 입력값을 그대로 되돌려주므로(비밀번호 포함) 사용하지 않는다.
    errors = [
        FieldError(
            field="body" if e["type"] == "json_invalid" else _field_name(e["loc"]),
            message=_translate(e),
        )
        for e in exc.errors()
    ]
    body = ErrorResponse(
        code="VALIDATION_ERROR", message="입력값을 확인해 주세요.", errors=errors
    )
    return JSONResponse(
        body.model_dump(), status_code=status.HTTP_422_UNPROCESSABLE_CONTENT
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _handle_app_error)
    app.add_exception_handler(HTTPException, _handle_http_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
