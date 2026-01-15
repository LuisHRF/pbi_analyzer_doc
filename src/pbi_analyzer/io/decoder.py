from __future__ import annotations

import json
import re
from typing import Any, Tuple

ENCODINGS: Tuple[str, ...] = ("utf-8", "utf-16-le", "utf-16-be", "utf-16", "latin-1")

_control_chars_re = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f]')


def decode_text(data: bytes) -> str:
    if data.startswith(b'\xff\xfe'):
        data = data[2:]
        encodings = ("utf-16-le",) + ENCODINGS
    elif data.startswith(b'\xfe\xff'):
        data = data[2:]
        encodings = ("utf-16-be",) + ENCODINGS
    elif data.startswith(b'\xef\xbb\xbf'):
        data = data[3:]
        encodings = ("utf-8",) + ENCODINGS
    else:
        encodings = ENCODINGS

    for enc in encodings:
        try:
            return data.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    
    return data.decode("utf-8", errors="replace")


_trailing_comma_re = re.compile(r",(\s*[}\]])")


def strip_json_comments(text: str) -> str:
    result = []
    i = 0
    in_string = False
    escape_next = False
    
    while i < len(text):
        char = text[i]
        
        if escape_next:
            result.append(char)
            escape_next = False
            i += 1
            continue
        
        if char == '\\' and in_string:
            result.append(char)
            escape_next = True
            i += 1
            continue
        
        if char == '"' and not escape_next:
            in_string = not in_string
            result.append(char)
            i += 1
            continue
        
        if not in_string:
            if text[i:i+2] == '//':
                while i < len(text) and text[i] not in '\r\n':
                    i += 1
                continue
            if text[i:i+2] == '/*':
                i += 2
                while i < len(text) - 1:
                    if text[i:i+2] == '*/':
                        i += 2
                        break
                    i += 1
                continue
        
        result.append(char)
        i += 1
    
    return ''.join(result)


def remove_trailing_commas(text: str) -> str:
    return re.sub(_trailing_comma_re, r"\1", text)


def remove_control_chars(text: str) -> str:
    return re.sub(_control_chars_re, "", text)


def clean_schema_text(text: str) -> str:
    text = remove_control_chars(text)
    text = strip_json_comments(text)
    text = remove_trailing_commas(text)
    return text


def load_schema_json(text: str) -> Any:
    cleaned = clean_schema_text(text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        cleaned = cleaned.replace('\\"', '"').replace('\\\\', '\\')
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            raise e
