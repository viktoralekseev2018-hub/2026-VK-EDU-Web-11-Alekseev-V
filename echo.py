"""Самостоятельное WSGI-приложение без Django."""
from email.parser import BytesParser
from urllib.parse import parse_qsl


def post_params(environ):
    size = int(environ.get("CONTENT_LENGTH") or 0)
    if size > 1_048_576 or size < 0:
        raise ValueError
    body = environ["wsgi.input"].read(size)
    content_type = environ.get("CONTENT_TYPE", "")
    if content_type.startswith("multipart/form-data"):
        message = BytesParser().parsebytes(b"Content-Type: " + content_type.encode("latin1") + b"\r\n\r\n" + body)
        return [(part.get_param("name", header="content-disposition"),
                 part.get_filename() or part.get_payload(decode=True).decode("utf-8", "replace"))
                for part in message.walk() if part.get_content_disposition() == "form-data"]
    return parse_qsl(body.decode("utf-8"), keep_blank_values=True)


def application(environ, start_response):
    try:
        query = parse_qsl(environ.get("QUERY_STRING", ""), keep_blank_values=True)
        form = post_params(environ) if environ["REQUEST_METHOD"] == "POST" else []
        lines = []
        for method, params in (("GET", query), ("POST", form)):
            lines.append(method)
            lines.extend(f"{key} = {value}" for key, value in params)
        body = ("\n".join(lines) + "\n").encode("utf-8")
        status = "200 OK"
    except ValueError:
        body, status = b"Invalid form or size over 1 MiB", "400 Bad Request"
    start_response(status, [("Content-Type", "text/plain; charset=utf-8"), ("Content-Length", str(len(body)))])
    return [body]
