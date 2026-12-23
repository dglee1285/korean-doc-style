"""한국어 업무 문서 문체 검사.

사용법: python check_style.py 문서.md [문서2.md ...]
        python check_style.py -        (표준 입력)

종료 코드: 0 통과, 1 검출 있음, 2 파일 오류
"""

import re
import sys
import unicodedata
from pathlib import Path

NARRATIVE = "~다 서술문"
COLLOQUIAL = "입말 동사"
SPACING = "띄어 쓴 조사"
SYMBOL = "자판 밖 기호"
CATEGORIES = (NARRATIVE, COLLOQUIAL, SPACING, SYMBOL)

# 검사 제외 구간은 같은 길이의 빈 글자로 바꿔 열 위치를 유지
MASK = "\x00"

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"(`+)(.+?)\1")
URL = re.compile(r"https?://[^\s)>\]가-힣]+")
QUOTES = (
    re.compile(r'"[^"\n]+"'),
    re.compile(r"“[^”\n]+”"),
    # 영문 축약형(don't)의 작은따옴표는 인용으로 처리하지 않음
    re.compile(r"(?<![A-Za-z0-9])'[^'\n]+'(?![A-Za-z0-9])"),
    re.compile(r"‘[^’\n]+’"),
)
LIST_MARKER = re.compile(r"^\s*(?:>\s*)*(?:[-*+]\s+(?:\[[ xX]\]\s+)?|\(?\d+[.)]\s+)")

# "다"로 끝나지만 서술문이 아닌 말
NOT_NARRATIVE = re.compile(r"(?:보다|마다|바다|(?<![가-힣])(?:판다|소다|다))$")
NARRATIVE_END = re.compile(r"[가-힣]*다(?=\s*(?:[.!?]|[*_)]*\s*(?:\||$)))")

COLLOQUIAL_VERBS = re.compile(
    r"(?<![가-힣])(?:"
    r"돈다|돌아간다|돌아가[는며면]|돌고"
    r"|부른다|부르[는고며면]|불러[가-힣]*"
    r"|맡[는은고며아았기][가-힣]*|맡음"
    r"|(?<!붙여 )(?<!띄어 )(?:쓴다|쓰[는고며면]|써서|씀)"
    r"|본다|보[는며면](?![가-힣])|봐[야서도]?(?![가-힣])|봤[가-힣]*"
    r"|올린다?|올리[는고며면기]|올려[가-힣]*|올렸[가-힣]*"
    r"|켠다?|켜[는고며면기서야]|켜짐|켰[가-힣]*"
    r"|고른다?|고르[는고며면기]|골라[가-힣]*|골랐[가-힣]*"
    r"|누른다?|누르[는고며면기]|누름|눌러[가-힣]*|눌렀[가-힣]*"
    r"|들어온다?|들어오[는고며면기]|들어와[가-힣]*|들어옴|들어왔[가-힣]*"
    r"|단추"
    r")"
)

PARTICLE = (
    r"(?:(?:에서|에게|으로|까지|부터|처럼|로|에|와|과)(?:는|도|만|의)?"
    r"|은|는|이|가|을|를|의|도|만|보다|이나)"
)
SPACED_PARTICLE = re.compile(
    r"[A-Za-z0-9%)\]`][*_]*[ \t]+[*_]*(" + PARTICLE + r")(?![가-힣A-Za-z0-9])"
)


def blank(match):
    """따옴표와 백틱은 남기고 안쪽만 가림. 백틱 뒤 조사 검사에 필요."""
    text = match.group(0)
    return text[0] + MASK * (len(text) - 2) + text[-1]


def mask_line(line):
    line = INLINE_CODE.sub(blank, line)
    line = URL.sub(lambda m: MASK * len(m.group(0)), line)
    for pattern in QUOTES:
        line = pattern.sub(blank, line)
    return line


def is_off_keyboard(char):
    if char.isascii():
        return False
    if char == "ㆍ":  # 아래아. 문자로 분류되지만 가운뎃점 대용으로 쓰임
        return True
    category = unicodedata.category(char)
    return category[0] in "PS" or category == "No"


def check_text(text):
    """(줄 번호, 항목, 표현) 목록 반환."""
    found = []
    fence = None
    for number, raw in enumerate(text.splitlines(), 1):
        marker = FENCE.match(raw)
        if fence:
            if marker and marker.group(1).startswith(fence):
                fence = None
            continue
        if marker:
            fence = marker.group(1)
            continue

        line = mask_line(raw)
        for match in NARRATIVE_END.finditer(line):
            if not NOT_NARRATIVE.search(match.group(0)):
                found.append((number, NARRATIVE, match.group(0)))
        for match in COLLOQUIAL_VERBS.finditer(line):
            found.append((number, COLLOQUIAL, match.group(0)))
        body = LIST_MARKER.sub("", line)
        for match in SPACED_PARTICLE.finditer(body):
            found.append((number, SPACING, match.group(0).replace(MASK, "")))
        for char in line:
            if is_off_keyboard(char):
                found.append((number, SYMBOL, char))
    return found


def read_source(source):
    data = sys.stdin.buffer.read() if source == "-" else Path(source).read_bytes()
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp949")


def main(sources):
    # 윈도우 콘솔 기본 인코딩에서 한글과 기호가 깨지는 문제 방지
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    if not sources:
        print(__doc__.strip(), file=sys.stderr)
        return 2

    failed = False
    for source in sources:
        try:
            found = check_text(read_source(source))
        except (OSError, UnicodeDecodeError) as error:
            print(f"{source}: 읽기 실패 ({error})", file=sys.stderr)
            return 2
        print(f"{source}: {'검출 ' + str(len(found)) + '건' if found else '통과'}")
        for category in CATEGORIES:
            hits = [item for item in found if item[1] == category]
            print(f"  {category}: {len(hits)}")
            for number, _, expression in hits:
                print(f"    {number}행: {expression}")
        failed = failed or bool(found)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
